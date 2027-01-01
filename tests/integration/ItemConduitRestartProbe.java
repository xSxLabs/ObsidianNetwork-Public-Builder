package dev.obsidiannetwork.restarttest;

import com.google.gson.GsonBuilder;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.blockentity.ConduitBundleBlockEntity;
import dev.obsidiannetwork.blockentity.LogisticsCableBlockEntity;
import dev.obsidiannetwork.conduit.ConduitNetworkManager;
import dev.obsidiannetwork.conduit.ConduitRuntime;
import dev.obsidiannetwork.conduit.ConduitType;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.capabilities.Capabilities;

/** CI only. Exercises a real saved world across two independent server JVMs. */
@EventBusSubscriber(modid = "obsidiannetwork")
public final class ItemConduitRestartProbe {
    private static final String PHASE = System.getenv("ON_ITEM_RESTART_PHASE");
    private static final int Y = 100;
    private static int ticks;
    private static int stage;
    private static int stageStart;
    private static boolean done;
    private static final Map<String, Object> report = new LinkedHashMap<>();

    @SubscribeEvent
    public static void tick(ServerTickEvent.Post event) {
        if (PHASE == null || done) return;
        MinecraftServer server = event.getServer();
        if (!server.isDedicatedServer()) throw new IllegalStateException("Restart probe requires a dedicated server");
        ticks++;
        try {
            ServerLevel level = server.overworld();
            if (ticks == 1) {
                check(PHASE.equals("before") || PHASE.equals("after"), "Unknown phase");
                report.put("phase", PHASE);
                report.put("server_jvm_pid", ProcessHandle.current().pid());
                report.put("server_jvm_started", ProcessHandle.current().info().startInstant().orElseThrow().toString());
                report.put("session", System.getenv("ON_ITEM_RESTART_SESSION"));
                report.put("topologies", new String[]{"three_bundles", "three_standalone", "bundle_standalone_bundle", "standalone_bundle_standalone", "filtered_standalone", "filtered_mixed"});
                // Actual chunk tickets make block entities tick without any connected players.
                server.getCommands().performPrefixedCommand(server.createCommandSourceStack(), "forceload add 0 0 31 31");
                return;
            }
            if (ticks < 40) return;
            if (stage == 0) {
                if (PHASE.equals("before")) {verifyVillagerEggs(level);verifyNaturalFacilities(level);verifyPlainsVillage(level);}
                for (int lane = 0; lane < 4; lane++) {
                    if (PHASE.equals("before")) create(level, lane);
                    else {
                        verifyModes(level, lane);
                        verifyContents(level, lane, false);
                        chest(level, source(lane)).setItem(0, new ItemStack(Items.GOLD_INGOT, 7));
                        chest(level, source(lane)).setItem(1, new ItemStack(Items.REDSTONE, 9));
                    }
                }
                // Preserve explicit sparse filter slots as well as empty
                // ghost positions across both dedicated-server JVMs.
                // B467: true source-filter tests on both pure and mixed ITEM routes.
                for (int lane = 4; lane < 6; lane++) {
                    if (PHASE.equals("before")) create(level, lane);
                    else {
                        verifyModes(level, lane);
                        verifyActiveSuctionFilter(level, lane, 5);
                        chest(level, source(lane)).setItem(0, new ItemStack(Items.DIAMOND, 7));
                    }
                }
                if (PHASE.equals("after")) report.put("active_filter_loaded_from_disk", true);
                verifyFilterFixture(level);
                // This fixture never configures an item whitelist. A blank
                // eighteen-slot saved filter must still behave as unrestricted
                // after the same world is loaded by the second JVM.
                var standaloneSource = (LogisticsCableBlockEntity) level.getBlockEntity(cable(1,0));
                check(standaloneSource.cableFilters(Direction.WEST).isEmpty(),
                    "Empty standalone filter ghost slots loaded as nonempty allowlist: "
                    + standaloneSource.cableFilters(Direction.WEST));
                // Snapshot the actual world-derived connection state before any
                // post-restart transfer. This distinguishes lost NBT / broken
                // connectivity from a non-running standalone block-entity ticker.
                report.put("initial_cable_topology", diagnostics(level));
                stage = 1;
                stageStart = ticks;
            }
            if (stage == 1 && allDrained(level)) {
                // B468: keep the shared restart hook stable for wireless CI injections.
                if (!filteredDiamondsDelivered(level) || ticks - stageStart < 50) return;
                for (int lane = 0; lane < 4; lane++) {
                    verifyModes(level, lane);
                    verifyContents(level, lane, PHASE.equals("after"));
                }
                for (int lane = 4; lane < 6; lane++)
                    verifyActiveSuctionFilter(level, lane, PHASE.equals("before") ? 5 : 12);
                report.put("active_filter_runtime_verified", true);
                System.out.println("V174_ITEM_CABLE_ACTIVE_ALLOWLIST_RESTART_467 PASS phase=" + PHASE);
                report.put("transfer_ticks", ticks - stageStart);
                report.put("endpoint_diagnostics", diagnostics(level));
                if (PHASE.equals("before")) finish(server, true, null);
                else {
                    // Preserve the route's endpoints, physically disconnect the middle.
                    for (int lane = 0; lane < 4; lane++) {
                        level.setBlock(cable(lane, 1), Blocks.AIR.defaultBlockState(), 3);
                        chest(level, source(lane)).setItem(0, new ItemStack(Items.COAL, 2));
                    }
                    stage = 2;
                    stageStart = ticks;
                }
            } else if (stage == 2 && ticks - stageStart >= 60) {
                for (int lane = 0; lane < 4; lane++) {
                    check(count(chest(level, source(lane)), Items.COAL) == 2, "Disconnected source changed: lane=" + lane);
                    check(count(chest(level, target(lane)), Items.COAL) == 0, "Disconnected route transported: lane=" + lane);
                    placeCable(level, lane, 1);
                }
                report.put("disconnect_ticks", ticks - stageStart);
                stage = 3;
                stageStart = ticks;
            } else if (stage == 3 && allDrained(level)) {
                for (int lane = 0; lane < 4; lane++) {
                    Map<String, Integer> expected = expected(true);
                    expected.put(id(Items.COAL), 2);
                    check(contents(chest(level, target(lane))).equals(expected), "Reconnect integrity failed: lane=" + lane);
                    verifyModes(level, lane);
                }
                for (int lane = 4; lane < 6; lane++)
                    verifyActiveSuctionFilter(level, lane, 12);
                report.put("active_filter_after_reconnect", true);
                report.put("reconnect_ticks", ticks - stageStart);
                report.put("item_conservation", true);
                report.put("configuration_preserved", true);
                finish(server, true, null);
            }
            if (ticks > 1200) {
                // CI-only failure forensics, NEVER a transport workaround: collect
                // the blocked inventory, try exactly one direct invocation of the
                // existing private transport method, then still FAIL the test.
                // This distinguishes a missing automatic BE ticker invocation
                // from a broken endpoint scan/capability/insert path.
                if (PHASE.equals("after") && stage == 1) {
                    try {
                        report.put("standalone_direct_transfer_diagnostic", diagnoseStandaloneTransfer(level));
                    } catch (Throwable diagnosticError) {
                        report.put("standalone_direct_transfer_error", diagnosticError.toString());
                    }
                }
                throw new IllegalStateException("Transport timed out: " + diagnostics(level));
            }
        } catch (Throwable failure) {
            failure.printStackTrace();
            try { report.put("failure_diagnostics", diagnostics(server.overworld())); }
            catch (Throwable diagnosticFailure) { report.put("diagnostic_error", diagnosticFailure.toString()); }
            finish(server, false, failure.toString());
        }
    }

    /** Exercise the same vanilla entity-stack configuration used by spawn eggs. */
    private static void verifyVillagerEggs(ServerLevel level) {
        if(!"1.7.9".equals(System.getenv("GITHUB_REF_NAME"))&&!"1.7.9-v23".equals(System.getenv("GITHUB_REF_NAME")))return;
        for(String profession:new String[]{"network_technician","network_engineer","network_nuclear_engineer"}){
            var id=net.minecraft.resources.Identifier.parse("obsidiannetwork:"+profession+"_spawn_egg");
            var item=BuiltInRegistries.ITEM.getOptional(id).orElseThrow();
            check(item instanceof net.minecraft.world.item.SpawnEggItem,"Expected native spawn egg: "+id);
            var stack=new ItemStack(item);
            var data=stack.get(net.minecraft.core.component.DataComponents.ENTITY_DATA);
            check(data!=null&&data.type()==net.minecraft.world.entity.EntityType.VILLAGER,"Expected vanilla villager data: "+id);
            var type=net.minecraft.world.entity.EntityType.VILLAGER;
            var villager=type.create(level,net.minecraft.world.entity.EntityType.createDefaultStackConfig(level,stack,null),new BlockPos(4,Y+5,4),net.minecraft.world.entity.EntitySpawnReason.SPAWN_ITEM_USE,false,false);
            check(villager!=null,"Failed to construct villager from egg "+id);
            var key=net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.VILLAGER_PROFESSION,net.minecraft.resources.Identifier.parse("obsidiannetwork:"+profession));
            check(villager.getVillagerData().profession().is(key)&&villager.getVillagerData().level()==1,"Incorrect egg profession or level "+id);
            villager.discard();
        }
        report.put("villager_spawn_egg_professions_verified",true);
        System.out.println("V42_NATIVE_VILLAGER_SPAWN_EGG_PROFESSIONS_PASS");
    }

    /** Real vanilla plains village generation after the additive pool injection. */
    private static void verifyPlainsVillage(ServerLevel level) {
        if(!"1.7.9".equals(System.getenv("GITHUB_REF_NAME"))&&!"1.7.9-v23".equals(System.getenv("GITHUB_REF_NAME")))return;
        var pools=level.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.TEMPLATE_POOL);
        for(String biome:new String[]{"plains","desert","savanna","snowy","taiga"}){
            var pool=pools.get(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.TEMPLATE_POOL,
                net.minecraft.resources.Identifier.parse("minecraft:village/"+biome+"/houses"))).orElseThrow().value();
            var accessor=(dev.obsidiannetwork.mixin.V38VillagePoolAccessor)(Object)pool;
            check(pool.size()>10,"Vanilla house pool lost candidates "+biome);
            check(accessor.xsx$raw().stream().noneMatch(e->e.getFirst().toString().contains("obsidiannetwork:network_village_workshop")),
                "Vanilla pool must not be mutated "+biome);
            check(accessor.xsx$raw().stream().filter(e->e.getFirst().toString().contains("minecraft:village/"+biome+"/houses/")).count()>5,
                "Vanilla residential and workplace templates lost "+biome);
            check(pool.getMaxSize(level.getStructureManager())>0,"Invalid house pool maximum height "+biome);
        }
        var registry=level.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.STRUCTURE);
        var holder=registry.get(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.STRUCTURE,
            net.minecraft.resources.Identifier.parse("minecraft:village_plains"))).orElseThrow();
        int selectedCount=0;
        for(int i=0;i<1024;i++)if(dev.obsidiannetwork.village.V44VillagePlacement.selected(123456789L,i*32,i*17))selectedCount++;
        check(selectedCount>=440&&selectedCount<=584,"Expected approximately half selected villages, got "+selectedCount);
        int houses=0,checked=0;boolean workshop=false;
        var seen=new java.util.HashSet<BlockPos>();
        // Search a bounded number of actual fresh vanilla villages; a pool
        // entry alone is no longer sufficient to pass this test.
        for(int attempt=0;attempt<20&&!workshop;attempt++){
            int ox=(attempt%5-2)*1536,oz=(attempt/5-2)*1536;
            var found=level.getChunkSource().getGenerator().findNearestMapStructure(level,net.minecraft.core.HolderSet.direct(holder),new BlockPos(ox,64,oz),16,false);
            if(found==null||!seen.add(found.getFirst()))continue;
            var pos=found.getFirst();var chunk=level.getChunk(pos.getX()>>4,pos.getZ()>>4);
            var start=chunk.getStartForStructure(holder.value());
            if(start==null||!start.isValid())continue;
            checked++;
            for(var piece:start.getPieces()){
                if(!(piece instanceof net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece e))continue;
                String template=e.getElement().toString();
                if(template.contains("minecraft:village/plains/houses/plains_small_house")||
                   template.contains("minecraft:village/plains/houses/plains_medium_house")||
                   template.contains("minecraft:village/plains/houses/plains_big_house"))houses++;
                if(!template.contains("obsidiannetwork:network_village_workshop"))continue;
                var startChunk=start.getChunkPos();
                check(dev.obsidiannetwork.village.V44VillagePlacement.selected(level.getSeed(),startChunk.getMinBlockX(),startChunk.getMinBlockZ()),
                    "Workshop appeared outside selected half of village starts");
                check(start.getPieces().stream().filter(q->q instanceof net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece pe&&pe.getElement().toString().contains("obsidiannetwork:network_village_workshop")).count()==1,
                    "More than one workshop in village");
                var bb=e.getBoundingBox();
                for(int cx=bb.minX()>>4;cx<=bb.maxX()>>4;cx++)
                 for(int cz=bb.minZ()>>4;cz<=bb.maxZ()>>4;cz++)level.getChunk(cx,cz);
                int doorLower=0,doorUpper=0;var stations=new java.util.HashSet<String>();
                for(int x=bb.minX();x<=bb.maxX();x++)
                 for(int z=bb.minZ();z<=bb.maxZ();z++)
                  for(int y=bb.minY();y<=Math.min(bb.maxY(),bb.minY()+7);y++){
                   var state=level.getBlockState(new BlockPos(x,y,z));
                   if(state.is(Blocks.DARK_OAK_DOOR)){
                    if(state.getValue(net.minecraft.world.level.block.DoorBlock.HALF)==net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER)doorLower++;
                    else doorUpper++;
                   }
                   String id=BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString();
                   if(id.equals("obsidiannetwork:storage_drive")||id.equals("obsidiannetwork:template_creator")||id.equals("obsidiannetwork:reactor_controller"))stations.add(id);
                  }
                check(doorLower==2&&doorUpper==2&&stations.size()==3,"Workshop did not actually place both doors and all workstations: "+doorLower+"/"+doorUpper+" "+stations);
                workshop=true;report.put("workshop_position",bb.toString());break;
            }
        }
        check(checked>0&&houses>0,"No vanilla residential houses in tested newly generated plains villages");
        check(workshop,"No naturally placed workshop with both doors in 20 sampled plains village searches");
        report.put("plains_village_residential_houses",houses);
        report.put("plains_village_workshop_placed",true);
        report.put("workshop_selection_1024",selectedCount);
        System.out.println("V44_VILLAGE_HALF_SELECTION_NATIVE_POOLS_UNCHANGED_PASS selected="+selectedCount);
        System.out.println("V43_REAL_VILLAGE_WORKSHOP_DOORS_PASS houses="+houses+" villages="+checked);
    }

    /** Actual normal worldgen, never /place or a mocked template. */
    private static void verifyNaturalFacilities(ServerLevel level) {
        if(!"1.7.9".equals(System.getenv("GITHUB_REF_NAME"))&&!"1.7.9-v23".equals(System.getenv("GITHUB_REF_NAME")))return;
        var registry=level.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.STRUCTURE);
        check(registry.get(net.minecraft.tags.TagKey.create(net.minecraft.core.registries.Registries.STRUCTURE,
            net.minecraft.resources.Identifier.parse("obsidiannetwork:reactor_facilities"))).isEmpty(),"Aggregate locate tag must not exist");
        report.put("natural_worldgen_seed",level.getSeed());
        var origin=new BlockPos(4096,64,4096);
        for(String group:new String[]{"single","double","triple"}){
        var key=net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.STRUCTURE,
            net.minecraft.resources.Identifier.parse("obsidiannetwork:"+group));
        var holder=registry.get(key).orElseThrow();
        var found=level.getChunkSource().getGenerator().findNearestMapStructure(level,net.minecraft.core.HolderSet.direct(holder),origin,24,false);
        check(found!=null,"Natural facility locate returned no result in a fresh normal world");
        var pos=found.getFirst();
        var chunk=level.getChunk(pos.getX()>>4,pos.getZ()>>4);
        var start=chunk.getStartForStructure(found.getSecond().value());
        check(start!=null&&start.isValid()&&!start.getPieces().isEmpty(),"Locate did not lead to a valid generated facility");
        var bb=start.getPieces().get(0).getBoundingBox();
        int modBlocks=0,buildingBlocks=0;
        for(int x=bb.minX();x<=bb.maxX()&&modBlocks==0&&buildingBlocks<16;x+=2){
            for(int z=bb.minZ();z<=bb.maxZ()&&modBlocks==0&&buildingBlocks<16;z+=2){
                for(int y=bb.minY();y<=Math.min(bb.maxY(),bb.minY()+8);y++){
                    var block=level.getBlockState(new BlockPos(x,y,z)).getBlock();
                    String id=BuiltInRegistries.BLOCK.getKey(block).toString();
                    if(id.startsWith("obsidiannetwork:"))modBlocks++;
                    if(id.equals("minecraft:stone_bricks")||id.equals("minecraft:gray_concrete")||id.equals("minecraft:iron_bars")||id.equals("minecraft:bricks"))buildingBlocks++;
                }
            }
        }
        check(modBlocks>0||buildingBlocks>=16,"Facility start exists but its building blocks were not placed");
        report.put("natural_facility_located",true);
        report.put("natural_facility_generated",true);
        report.put("natural_facility_position_"+group,pos.toString());
        System.out.println("V38_REAL_NATURAL_FACILITY_WORLDGEN_PASS group="+group+" pos="+pos+" modBlocks="+modBlocks+" buildingBlocks="+buildingBlocks);
        }
    }

    private static void create(ServerLevel level, int lane) {
        level.setBlock(source(lane), Blocks.CHEST.defaultBlockState(), 3);
        level.setBlock(target(lane), Blocks.CHEST.defaultBlockState(), 3);
        for (int i = 0; i < 3; i++) placeCable(level, lane, i);
        for (int end : new int[]{0, 2}) {
            var entity = level.getBlockEntity(cable(lane, end));
            Direction side = end == 0 ? Direction.WEST : Direction.EAST;
            if (entity instanceof ConduitBundleBlockEntity bundle) {
                bundle.setConduitFlags(ConduitBundleBlockEntity.Layer.ITEM, side, end == 2, end == 0);
            } else if (entity instanceof LogisticsCableBlockEntity cable) {
                cable.setMode(side, end == 0 ? LogisticsCableBlockEntity.Mode.IMPORT : LogisticsCableBlockEntity.Mode.EXPORT);
            } else throw new IllegalStateException("Missing endpoint block entity");
        }
        // A sparse, legitimate filter on an unused upward-facing IMPORT port
        // must persist without activating the unfiltered WEST source port.
        if (lane == 1) {
            var mid = (LogisticsCableBlockEntity) level.getBlockEntity(cable(lane, 1));
            mid.setMode(Direction.UP, LogisticsCableBlockEntity.Mode.IMPORT);
            check(mid.setCableFilterSlot(Direction.UP, 7,
                    net.minecraft.resources.Identifier.fromNamespaceAndPath("minecraft", "diamond")),
                    "Cannot configure sparse saved ghost slot");
        }
        if (lane >= 4) {
            var filtered = (LogisticsCableBlockEntity) level.getBlockEntity(cable(lane, 0));
            check(filtered.setCableFilterSlot(Direction.WEST, 7, BuiltInRegistries.ITEM.getKey(Items.DIAMOND)),
                    "Cannot configure active suction filter lane=" + lane);
        }
        chest(level, target(lane)).setItem(0, new ItemStack(Items.COBBLESTONE, 37));
        chest(level, source(lane)).setItem(0, new ItemStack(Items.DIAMOND, 5));
        chest(level, source(lane)).setItem(1, new ItemStack(Items.EMERALD, 3));
    }

    private static void placeCable(ServerLevel level, int lane, int index) {
        boolean bundle = lane == 0 || lane == 2 && index != 1 || lane == 3 && index == 1 || lane == 5 && index == 1;
        level.setBlock(cable(lane, index), (bundle ? ObsidianNetwork.CONDUIT_BUNDLE.get() : ObsidianNetwork.ITEM_CABLE.get()).defaultBlockState(), 3);
        if (bundle) {
            var entity = (ConduitBundleBlockEntity) level.getBlockEntity(cable(lane, index));
            if (!entity.has(ConduitBundleBlockEntity.Layer.ITEM)) check(entity.add(ConduitBundleBlockEntity.Layer.ITEM), "Cannot install ITEM layer");
        }
    }

    private static void verifyModes(ServerLevel level, int lane) {
        for (int end : new int[]{0, 2}) {
            var entity = level.getBlockEntity(cable(lane, end));
            Direction side = end == 0 ? Direction.WEST : Direction.EAST;
            if (entity instanceof ConduitBundleBlockEntity bundle) {
                check(bundle.has(ConduitBundleBlockEntity.Layer.ITEM), "ITEM layer missing after restart");
                check(bundle.logisticsMode(ConduitBundleBlockEntity.Layer.ITEM, side) == (end == 0 ? 1 : 2), "Persisted GUI mode changed");
                check(bundle.conduitCanExtract(ConduitBundleBlockEntity.Layer.ITEM, side) == (end == 0), "Runtime extract mode changed");
                check(bundle.conduitCanInsert(ConduitBundleBlockEntity.Layer.ITEM, side) == (end == 2), "Runtime insert mode changed");
                var config = bundle.conduitNode(ConduitType.ITEM).config(side);
                check(config.extract() == (end == 0) && config.insert() == (end == 2), "Runtime node disagrees with persisted flags");
            } else if (entity instanceof LogisticsCableBlockEntity cable) {
                check(cable.mode(side) == (end == 0 ? LogisticsCableBlockEntity.Mode.IMPORT : LogisticsCableBlockEntity.Mode.EXPORT), "Standalone persisted mode changed");
            } else throw new IllegalStateException("Saved endpoint block entity missing at " + cable(lane, end));
        }
    }

    // B467_ACTIVE_FILTER_RUNTIME: verify actual ticks, inventory and persistence.
    private static boolean filteredDiamondsDelivered(ServerLevel level) {
        int expected = PHASE.equals("before") ? 5 : 12;
        for (int lane = 4; lane < 6; lane++)
            if (count(chest(level, target(lane)), Items.DIAMOND) != expected) return false;
        return true;
    }

    private static void verifyActiveSuctionFilter(ServerLevel level, int lane, int diamonds) {
        check(lane == 4 || lane == 5, "Invalid filtered fixture");
        var sourceCable = (LogisticsCableBlockEntity) level.getBlockEntity(cable(lane, 0));
        var diamond = BuiltInRegistries.ITEM.getKey(Items.DIAMOND);
        var emerald = BuiltInRegistries.ITEM.getKey(Items.EMERALD);
        check(sourceCable.mode(Direction.WEST) == LogisticsCableBlockEntity.Mode.IMPORT,
                "Filtered suction mode lost lane=" + lane);
        check(sourceCable.cableFilters(Direction.WEST).size() == 1
                && sourceCable.cableFilters(Direction.WEST).contains(diamond),
                "Active item filter lost lane=" + lane);
        check(diamond.equals(sourceCable.cableFilterAt(Direction.WEST, 7)),
                "Sparse filter slot 7 lost lane=" + lane);
        check(sourceCable.cableAllows(Direction.WEST, diamond)
                && !sourceCable.cableAllows(Direction.WEST, emerald),
                "Allowlist unexpectedly accepts emerald lane=" + lane);
        check(count(chest(level, source(lane)), Items.EMERALD) == 3,
                "Filtered emerald removed from source lane=" + lane);
        check(count(chest(level, source(lane)), Items.DIAMOND) == 0,
                "Allowed diamonds still in source lane=" + lane);
        check(count(chest(level, target(lane)), Items.DIAMOND) == diamonds,
                "Diamond count mismatch lane=" + lane);
        check(count(chest(level, target(lane)), Items.EMERALD) == 0,
                "Filtered emerald leaked into target lane=" + lane);
        check(count(chest(level, target(lane)), Items.COBBLESTONE) == 37,
                "Target prefill corrupted lane=" + lane);
    }

    private static void verifyFilterFixture(ServerLevel level) {
        // Lane 1 WEST is a deliberately unfiltered source; blank 18-slot
        // serialized placeholders must never become an implicit whitelist.
        var sourceCable = (LogisticsCableBlockEntity) level.getBlockEntity(cable(1, 0));
        check(sourceCable.cableFilters(Direction.WEST).isEmpty(),
                "Unconfigured standalone source became filtered after reload");
        var mid = (LogisticsCableBlockEntity) level.getBlockEntity(cable(1, 1));
        check(mid.mode(Direction.UP) == LogisticsCableBlockEntity.Mode.IMPORT,
                "Sparse filter side mode not persisted");
        var expected = net.minecraft.resources.Identifier.fromNamespaceAndPath("minecraft", "diamond");
        check(expected.equals(mid.cableFilterAt(Direction.UP, 7)),
                "Sparse filter slot 7 was not preserved");
        check(mid.cableFilters(Direction.UP).size() == 1 &&
              mid.cableFilters(Direction.UP).contains(expected),
                "Explicit whitelist was not preserved");
        for (int i = 0; i < 18; ++i)
            if (i != 7)
                check(mid.cableFilterAt(Direction.UP, i) == null,
                        "Empty ghost position became a filter: slot=" + i);
        System.out.println("ITEM_STANDALONE_SPARSE_FILTER_PERSISTENCE_GATE PASS phase=" + PHASE);
    }

    private static Map<String, Object> diagnoseStandaloneTransfer(ServerLevel level) throws ReflectiveOperationException {
        Map<String, Object> observation = new LinkedHashMap<>();
        observation.put("before_source", contents(chest(level, source(1))));
        observation.put("before_target", contents(chest(level, target(1))));
        var entity = level.getBlockEntity(cable(1, 0));
        check(entity instanceof LogisticsCableBlockEntity, "Pure standalone source no longer a logistics cable");
        var cable = (LogisticsCableBlockEntity) entity;
        observation.put("source_fluid", cable.isFluid());
        observation.put("source_west_mode", cable.mode(Direction.WEST).name());
        observation.put("source_west_filters", cable.cableFilters(Direction.WEST).toString());
        observation.put("filter_allows_gold", cable.cableAllows(Direction.WEST, BuiltInRegistries.ITEM.getKey(Items.GOLD_INGOT)));
        observation.put("filter_allows_redstone", cable.cableAllows(Direction.WEST, BuiltInRegistries.ITEM.getKey(Items.REDSTONE)));
        var exports = LogisticsCableBlockEntity.class.getDeclaredMethod("exports");
        exports.setAccessible(true);
        observation.put("discovered_exports", ((java.util.List<?>) exports.invoke(cable)).size());
        var transfer = LogisticsCableBlockEntity.class.getDeclaredMethod("transferItem", Direction.class);
        transfer.setAccessible(true);
        transfer.invoke(cable, Direction.WEST);
        observation.put("after_direct_source", contents(chest(level, source(1))));
        observation.put("after_direct_target", contents(chest(level, target(1))));
        System.out.println("ITEM_STANDALONE_FAILURE_DIRECT_INVOCATION_DIAGNOSTIC " + observation);
        return observation;
    }

    private static Map<String, Object> diagnostics(ServerLevel level) {
        Map<String, Object> result = new LinkedHashMap<>();
        for (int lane = 0; lane < 4; lane++) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("source", contents(chest(level, source(lane))));
            row.put("target", contents(chest(level, target(lane))));
            row.put("source_chunk_loaded", level.hasChunkAt(source(lane)));
            row.put("target_chunk_loaded", level.hasChunkAt(target(lane)));
            row.put("source_item_capability_available", level.getCapability(Capabilities.Item.BLOCK, source(lane), Direction.EAST) != null);
            row.put("target_item_capability_available", level.getCapability(Capabilities.Item.BLOCK, target(lane), Direction.WEST) != null);
            for (int end : new int[]{0, 2}) {
                Direction side = end == 0 ? Direction.WEST : Direction.EAST;
                String prefix = end == 0 ? "source_" : "target_";
                var endpoint = level.getBlockEntity(cable(lane, end));
                if (endpoint instanceof ConduitBundleBlockEntity bundle) {
                    row.put(prefix + "mode", bundle.logisticsMode(ConduitBundleBlockEntity.Layer.ITEM, side));
                    row.put(prefix + "flags", bundle.conduitFlags(ConduitBundleBlockEntity.Layer.ITEM, side));
                    var config = bundle.conduitNode(ConduitType.ITEM).config(side);
                    row.put(prefix + "node_extract", config.extract());
                    row.put(prefix + "node_insert", config.insert());
                } else if (endpoint instanceof LogisticsCableBlockEntity cable) {
                    row.put(prefix + "mode", cable.mode(side).name());
                }
            }
            row.put("mixed_component_positions",
                    ConduitRuntime.mixedPositions(level, cable(lane, 0), ConduitType.ITEM).toString());
            for (int i = 0; i < 3; i++) {
                var segment = level.getBlockEntity(cable(lane, i));
                row.put("cable_" + i + "_block", BuiltInRegistries.BLOCK.getKey(level.getBlockState(cable(lane, i)).getBlock()).toString());
                if (segment instanceof LogisticsCableBlockEntity standalone) {
                    row.put("cable_" + i + "_west", standalone.mode(Direction.WEST).name());
                    row.put("cable_" + i + "_east", standalone.mode(Direction.EAST).name());
                } else if (segment instanceof ConduitBundleBlockEntity b) {
                    row.put("cable_" + i + "_west", b.conduitFlags(ConduitBundleBlockEntity.Layer.ITEM, Direction.WEST));
                    row.put("cable_" + i + "_east", b.conduitFlags(ConduitBundleBlockEntity.Layer.ITEM, Direction.EAST));
                }
                if (segment instanceof ConduitBundleBlockEntity bundle) {
                    var network = ConduitNetworkManager.ensure(level, bundle.conduitNode(ConduitType.ITEM));
                    row.put("nodes", network.nodes().size());
                    row.put("extract_endpoints", network.endpoints(true).size());
                    row.put("insert_endpoints", network.endpoints(false).size());
                    break;
                }
            }
            result.put("lane_" + lane, row);
        }
        return result;
    }

    private static boolean allDrained(ServerLevel level) {
        for (int lane = 0; lane < 4; lane++) if (!chest(level, source(lane)).isEmpty()) return false;
        return true;
    }

    private static void verifyContents(ServerLevel level, int lane, boolean after) {
        check(chest(level, source(lane)).isEmpty(), "Source not empty: lane=" + lane);
        check(contents(chest(level, target(lane))).equals(expected(after)), "Exact item counts changed: lane=" + lane + ", contents=" + contents(chest(level, target(lane))));
    }

    private static Map<String, Integer> expected(boolean after) {
        Map<String, Integer> result = new LinkedHashMap<>();
        result.put(id(Items.COBBLESTONE), 37);
        result.put(id(Items.DIAMOND), 5);
        result.put(id(Items.EMERALD), 3);
        if (after) { result.put(id(Items.GOLD_INGOT), 7); result.put(id(Items.REDSTONE), 9); }
        return result;
    }

    private static String id(Item item) { return BuiltInRegistries.ITEM.getKey(item).toString(); }
    private static int count(ChestBlockEntity chest, Item item) { return contents(chest).getOrDefault(id(item), 0); }
    private static Map<String, Integer> contents(ChestBlockEntity chest) {
        Map<String, Integer> result = new LinkedHashMap<>();
        for (int slot = 0; slot < chest.getContainerSize(); slot++) {
            ItemStack stack = chest.getItem(slot);
            if (!stack.isEmpty()) result.merge(id(stack.getItem()), stack.getCount(), Integer::sum);
        }
        return result;
    }

    private static BlockPos source(int lane) { return new BlockPos(13, Y, 2 + lane * 4); }
    private static BlockPos cable(int lane, int index) { return new BlockPos(14 + index, Y, 2 + lane * 4); }
    private static BlockPos target(int lane) { return new BlockPos(17, Y, 2 + lane * 4); }
    private static ChestBlockEntity chest(ServerLevel level, BlockPos position) {
        var entity = level.getBlockEntity(position);
        if (!(entity instanceof ChestBlockEntity chest)) throw new IllegalStateException("Expected persisted chest at " + position);
        return chest;
    }
    private static void check(boolean ok, String message) { if (!ok) throw new IllegalStateException(message); }

    private static void finish(MinecraftServer server, boolean success, String error) {
        if (done) return;
        done = true;
        report.put("success", success);
        report.put("elapsed_ticks", ticks);
        if (error != null) report.put("error", error);
        try {
            Path output = Path.of(System.getenv("ON_ITEM_RESTART_REPORT"));
            Files.createDirectories(output.getParent());
            Files.writeString(output, new GsonBuilder().setPrettyPrinting().create().toJson(report));
            System.out.println("ITEM_CONDUIT_PROCESS_RESTART_PHASE phase=" + PHASE + " success=" + success + " pid=" + ProcessHandle.current().pid());
        } catch (Exception exception) {
            throw new IllegalStateException("Cannot write restart report", exception);
        } finally {
            // Vanilla's normal server shutdown saves and closes all world files.
            server.halt(false);
        }
    }
}
