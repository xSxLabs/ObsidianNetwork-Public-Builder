from pathlib import Path
import os,re,json

J=Path(os.environ.get("V1_SOURCE_ROOT","work/src/main/java"))/"dev/obsidiannetwork"
R=Path(os.environ.get("V1_RESOURCE_ROOT","work/src/main/resources"))
P=Path(os.environ.get("V1_PROJECT_ROOT","work"))
def write(rel,s):
    p=J/rel
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s,encoding="utf-8")

write("compat/ae2/SystemMigratorAeBridge.java",r'''package dev.obsidiannetwork.compat.ae2;

import appeng.api.config.Actionable;
import appeng.api.networking.security.IActionSource;
import appeng.api.stacks.AEItemKey;
import appeng.api.stacks.AEFluidKey;
import appeng.api.stacks.AEKey;
import appeng.api.storage.MEStorage;
import appeng.blockentity.networking.ControllerBlockEntity;
import dev.obsidiannetwork.core.*;
import dev.obsidiannetwork.platform.MinecraftItemStackCodec;
import dev.obsidiannetwork.fluidcell.FluidCellNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.neoforged.neoforge.transfer.fluid.FluidResource;
import net.neoforged.neoforge.transfer.transaction.Transaction;
import java.util.*;

public final class SystemMigratorAeBridge {
    private SystemMigratorAeBridge() {}
    private static final Map<ControllerBlockEntity,Cursor> CURSORS = new WeakHashMap<>();
    private static final class Cursor {
        List<AEKey> keys = List.of();
        int next;
        long refreshed = Long.MIN_VALUE;
    }
    public static boolean migrateOneBatch(ServerLevel world, BlockPos source, BlockPos target,
                                          NetworkRuntime rt, Set<ItemKey> filters, int limit) {
        if (!(world.getBlockEntity(source) instanceof ControllerBlockEntity controller)) return false;
        var node = controller.getMainNode().getNode();
        if (node == null || !node.isActive()) return false;
        var service = node.getGrid().getStorageService();
        var storage = service.getInventory();
        var actor = IActionSource.ofMachine(controller);
        var cursor = CURSORS.computeIfAbsent(controller, ignored -> new Cursor());
        long now = world.getGameTime();
        if (cursor.keys.isEmpty() || (cursor.next >= cursor.keys.size() && now-cursor.refreshed >= 20)) {
            cursor.keys = new ArrayList<>(service.getCachedInventory().keySet());
            cursor.next = 0;
            cursor.refreshed = now;
        }
        if (cursor.keys.isEmpty() || cursor.next >= cursor.keys.size()) return false;
        long deadline = System.nanoTime() + 2_000_000L;
        for (int n=0; n<64 && cursor.next<cursor.keys.size() && System.nanoTime()<deadline; n++) {
            AEKey key = cursor.keys.get(cursor.next++);
            if (key instanceof AEItemKey item) {
                var desc = new MinecraftItemStackCodec(world.registryAccess()).describe(item.toStack(1));
                if (!filters.isEmpty() && !filters.contains(desc.key())) continue;
                var dst = rt.storage();
                long room = dst.previewInsertExact(desc.key(),desc.canonicalPayload(),limit);
                if (room <= 0) continue;
                long request = Math.min(room, storage.extract(key,room,Actionable.SIMULATE,actor));
                if (request <= 0) continue;
                rt.descriptors().registerKnown(desc.key(),desc.canonicalPayload());
                long before = dst.index().amount(desc.key());
                long taken = storage.extract(key,request,Actionable.MODULATE,actor);
                if (taken <= 0) continue;
                long accepted;
                try {
                    accepted = dst.insertExact(desc.key(),desc.canonicalPayload(),taken);
                } catch (RuntimeException e) {
                    long committed = Math.max(0,Math.min(taken,dst.index().amount(desc.key())-before));
                    refund(storage,key,taken-committed,actor);
                    throw e;
                }
                refund(storage,key,taken-accepted,actor);
                if (accepted > 0) return true;
            } else if (key instanceof AEFluidKey fluid && filters.isEmpty()) {
                var resource = FluidResource.of(fluid.toStack(1));
                var tanks = NetworkTankAccess.tanks(world,target);
                int room;
                try (var tx = Transaction.openRoot()) {
                    room = FluidCellNetwork.insert(world,rt,tanks,resource,limit*1000,tx);
                }
                if (room <= 0) continue;
                int request = (int)Math.min(room,storage.extract(key,room,Actionable.SIMULATE,actor));
                if (request <= 0) continue;
                try (var tx = Transaction.openRoot()) {
                    int staged = FluidCellNetwork.insert(world,rt,tanks,resource,request,tx);
                    if (staged <= 0) continue;
                    long taken = storage.extract(key,staged,Actionable.MODULATE,actor);
                    if (taken != staged) {
                        refund(storage,key,taken,actor);
                        continue;
                    }
                    tx.commit();
                    return true;
                }
            }
        }
        return false;
    }
    private static void refund(MEStorage storage, AEKey key, long amount, IActionSource actor) {
        if (amount > 0 && storage.insert(key,amount,Actionable.MODULATE,actor)!=amount)
            throw new IllegalStateException("AE2 migration compensation rejected: "+key+" / "+amount);
    }
}
''')
# Replace only the existing tick body, preserving the block entity and its persisted settings.
p=J/"blockentity/SystemMigratorBlockEntity.java"
s=p.read_text(encoding="utf-8")
m=re.search(r'public\s+static\s+void\s+serverTick\s*\([^)]*\)\s*\{',s)
assert m, "System Migrator tick signature changed"
i=m.end()
depth=1
while depth:
    if s[i]=="{": depth+=1
    elif s[i]=="}": depth-=1
    i+=1
tick=r'''public static void serverTick(net.minecraft.world.level.Level level, net.minecraft.core.BlockPos pos,
                net.minecraft.world.level.block.state.BlockState state, SystemMigratorBlockEntity be) {
        if (!(level instanceof net.minecraft.server.level.ServerLevel world) || !be.enabled()) return;
        int interval=Math.max(1,20>>Math.min(4,be.speedUpgrades()));
        if (world.getGameTime()%interval!=0) return;
        var rt=dev.obsidiannetwork.network.WorldTopologyBridge.runtimeForAccessory(world,pos);
        if (rt==null || !rt.powered()) return;
        var mods=net.neoforged.fml.ModList.get();
        boolean rs=mods.isLoaded("refinedstorage"), ae=mods.isLoaded("ae2");
        if (!rs && !ae) return;
        int limit=Math.min(4096,64<<Math.min(4,be.stackUpgrades()));
        var direction=dev.obsidiannetwork.block.AttachmentPlateBlock.targetSide(state);
        var source=pos.relative(direction);
        if (migrateController(world,pos,source,rt,be.filterKeys(),limit,rs,ae)) return;
        for (var side:net.minecraft.core.Direction.values()) {
            if(side!=direction && migrateController(world,pos,pos.relative(side),rt,be.filterKeys(),limit,rs,ae)) return;
        }
    }
    private static boolean migrateController(net.minecraft.server.level.ServerLevel world,
            net.minecraft.core.BlockPos pos,net.minecraft.core.BlockPos source,
            dev.obsidiannetwork.core.NetworkRuntime rt,java.util.Set<dev.obsidiannetwork.core.ItemKey> filters,
            int limit,boolean rs,boolean ae) {
        if(!world.hasChunkAt(source)) return false;
        String id=net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(world.getBlockState(source).getBlock()).toString();
        if(!(rs&&id.equals("refinedstorage:controller")) && !(ae&&id.equals("ae2:controller"))) return false;
        var owner=dev.obsidiannetwork.claims.V178Claims.owner(world,source);
        if(owner!=null) {
            var targetOwner=dev.obsidiannetwork.claims.V178Claims.owner(world,pos);
            if(targetOwner==null || !dev.obsidiannetwork.claims.V178Claims.mayModify(world,source,targetOwner)) return false;
        }
        if(ae&&id.equals("ae2:controller"))
            return dev.obsidiannetwork.compat.ae2.SystemMigratorAeBridge.migrateOneBatch(world,source,pos,rt,filters,limit);
        return dev.obsidiannetwork.compat.refinedstorage.SystemMigratorRsBridge.migrateOneBatch(world,source,rt,filters,limit)
            || (filters.isEmpty() && dev.obsidiannetwork.compat.refinedstorage.SystemMigratorRsBridge.migrateFluidBatch(world,source,pos,rt,limit));
    }'''
p.write_text(s[:m.start()]+tick+s[i:],encoding="utf-8")
# Extend the existing RS bridge, preserving its established item implementation.
p=J/"compat/refinedstorage/SystemMigratorRsBridge.java"
s=p.read_text(encoding="utf-8")
extra=r'''
    public static boolean migrateFluidBatch(net.minecraft.server.level.ServerLevel world,net.minecraft.core.BlockPos source,
            net.minecraft.core.BlockPos target,dev.obsidiannetwork.core.NetworkRuntime rt,int limit) {
        var network=resolveNetwork(world,source,world.getBlockEntity(source));
        if(network==null) return false;
        var storage=network.getComponent(com.refinedmods.refinedstorage.api.network.storage.StorageNetworkComponent.class);
        var tanks=dev.obsidiannetwork.core.NetworkTankAccess.tanks(world,target);
        for(var entry:java.util.List.copyOf(storage.getAll())) {
            if(!(entry.resource() instanceof com.refinedmods.refinedstorage.common.support.resource.FluidResource fluid) || entry.amount()<=0) continue;
            var resource=net.neoforged.neoforge.transfer.fluid.FluidResource.of(fluid.fluid(),fluid.components());
            int room;
            try(var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){
                room=dev.obsidiannetwork.fluidcell.FluidCellNetwork.insert(world,rt,tanks,resource,(int)Math.min(entry.amount(),limit*1000L),tx);
            }
            if(room<=0)continue;
            int request=(int)Math.min(room,storage.extract(fluid,room,com.refinedmods.refinedstorage.api.core.Action.SIMULATE,com.refinedmods.refinedstorage.api.storage.Actor.EMPTY));
            if(request<=0)continue;
            try(var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){
                int staged=dev.obsidiannetwork.fluidcell.FluidCellNetwork.insert(world,rt,tanks,resource,request,tx);
                if(staged<=0)continue;
                long taken=storage.extract(fluid,staged,com.refinedmods.refinedstorage.api.core.Action.EXECUTE,com.refinedmods.refinedstorage.api.storage.Actor.EMPTY);
                if(taken!=staged){
                    if(taken>0 && storage.insert(fluid,taken,com.refinedmods.refinedstorage.api.core.Action.EXECUTE,com.refinedmods.refinedstorage.api.storage.Actor.EMPTY)!=taken)
                        throw new IllegalStateException("RS fluid migration compensation rejected");
                    continue;
                }
                tx.commit();
                return true;
            }
        }
        return false;
    }
'''
p.write_text(s[:s.rfind("}")]+extra+s[s.rfind("}"):],encoding="utf-8")
for lang in ("en_us","de_de"):
    p=R/"assets/obsidiannetwork/lang"/(lang+".json")
    d=json.loads(p.read_text(encoding="utf-8"))
    d["tooltip.obsidiannetwork.system_migrator"]="Migrates Refined Storage or Applied Energistics 2 complete to Network Storage"
    d["tooltip.obsidiannetwork.system_migrator.controller"]="Must be connected directly to the respective Refined Storage or Applied Energistics 2 Controller."
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
write("compat/SystemMigratorTooltip.java",r'''package dev.obsidiannetwork.compat;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class SystemMigratorTooltip {
    @SubscribeEvent public static void tooltip(ItemTooltipEvent event) {
        if(BuiltInRegistries.ITEM.getKey(event.getItemStack().getItem()).toString().equals("obsidiannetwork:system_migrator"))
            event.getToolTip().add(Component.translatable("tooltip.obsidiannetwork.system_migrator.controller"));
    }
}
''')
p=P/"build.gradle"
with p.open("a",encoding="utf-8") as f:
    f.write("\nrepositories { maven { url = 'https://api.modrinth.com/maven'; content { includeGroup 'maven.modrinth' } } }\ndependencies { compileOnly('maven.modrinth:ae2:nVSxZcom') { transitive = false } }\n")
print("V179_V24_AE2_RS_CONTROLLER_MIGRATOR_SOURCE_PASS")
