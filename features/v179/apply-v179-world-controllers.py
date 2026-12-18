#!/usr/bin/env python3
"""Manually activated, no-tick global weather/time control blocks."""
import os,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf8")
 assert s.count(old)==1,(rel,old,s.count(old))
 p.write_text(s.replace(old,new,1),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def add(rel,s):
 p=J/rel;p.parent.mkdir(parents=True,exist_ok=True)
 assert not p.exists(),rel
 p.write_text(s,"utf8")
for name,label,cls,commands,modes,ingredient in (
 ("network_weather_controller","Network Weather Controller","V179WeatherControllerBlock",["weather clear","weather rain","weather thunder"],["Clear","Rain","Thunder"],"minecraft:lightning_rod"),
 ("network_time_controller","Network Time Controller","V179TimeControllerBlock",["time set day","time set noon","time set night","time set midnight"],["Day","Noon","Night","Midnight"],"minecraft:clock"),
):
 field="V179_"+name.upper()
 anchor="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
 edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredBlock<dev.obsidiannetwork.worldcontrol.{cls}> {field} =
     BLOCKS.registerBlock("{name}",dev.obsidiannetwork.worldcontrol.{cls}::new,
       p -> p.mapColor(MapColor.METAL).strength(4.0F,12.0F).requiresCorrectToolForDrops());
   public static final DeferredItem<BlockItem> {field}_ITEM =
     ITEMS.registerSimpleBlockItem("{name}",{field});
'''+anchor)
 tab="            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());"
 edit("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)"+field+"_ITEM.get());")
 code=r'''package dev.obsidiannetwork.worldcontrol;
import com.mojang.serialization.MapCodec;
import dev.obsidiannetwork.claims.V178Claims;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.BlockHitResult;

/** Event-driven world control; no block entity, ticker, or privilege elevation. */
public final class CLASS extends Block {
 private static final MapCodec<CLASS> CODEC=simpleCodec(CLASS::new);
 private static final String[] COMMANDS=COMMAND_ARRAY;
 private static final String[] LABELS=LABEL_ARRAY;
 public static final IntegerProperty MODE=IntegerProperty.create("mode",0,COMMANDS.length-1);
 public CLASS(Properties props){super(props);registerDefaultState(stateDefinition.any().setValue(MODE,0));}
 @Override public MapCodec<CLASS> codec(){return CODEC;}
 @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> builder){builder.add(MODE);}
 @Override protected InteractionResult useWithoutItem(BlockState state,Level level,BlockPos pos,Player player,BlockHitResult hit){
  if(level.isClientSide())return InteractionResult.SUCCESS;
  if(!(level instanceof ServerLevel world)||!(player instanceof ServerPlayer sp))return InteractionResult.PASS;
  if(!V178Claims.mayModify(world,pos,sp.getUUID())||!world.mayInteract(sp,pos))return InteractionResult.FAIL;
  var source=sp.createCommandSourceStack();
  if(!Commands.hasPermission(Commands.LEVEL_GAMEMASTERS).test(source)){
   sp.sendOverlayMessage(Component.literal("World control requires operator permission."));
   return InteractionResult.FAIL;
  }
  int mode=state.getValue(MODE);
  if(player.isShiftKeyDown()){
   mode=(mode+1)%COMMANDS.length;
   world.setBlock(pos,state.setValue(MODE,mode),3);
   sp.sendOverlayMessage(Component.literal("Selected: "+LABELS[mode]+" | Right-click to apply"));
  }else{
   // Vanilla command implementation checks the player's original permissions.
   world.getServer().getCommands().performPrefixedCommand(source,COMMANDS[mode]);
  }
  return InteractionResult.SUCCESS;
 }
 @Override protected InteractionResult useItemOn(net.minecraft.world.item.ItemStack stack,BlockState state,Level world,BlockPos pos,Player p,net.minecraft.world.InteractionHand hand,BlockHitResult hit){
  return hand==net.minecraft.world.InteractionHand.MAIN_HAND?useWithoutItem(state,world,pos,p,hit):InteractionResult.PASS;
 }
}
'''
 code=code.replace("CLASS",cls).replace("COMMAND_ARRAY","{"+",".join(json.dumps(x) for x in commands)+"}").replace("LABEL_ARRAY","{"+",".join(json.dumps(x) for x in modes)+"}")
 add("worldcontrol/"+cls+".java",code)
 # Mode-specific static displays: weather glyphs and clock phases.
 for index,mode in enumerate(modes):
  texture=name+"_"+str(index)
  im=Image.open(A/"textures/block/ore_refinery_front.png").convert("RGBA")
  d=ImageDraw.Draw(im);d.rectangle((5,5,26,26),fill="#161126",outline="#8e5ac5")
  d.rectangle((7,7,24,24),outline="#593878")
  if name=="network_weather_controller":
   if index==0:
    d.ellipse((12,12,20,20),fill="#ffc65c")
    for x,y in [(16,9),(16,23),(9,16),(23,16),(10,10),(22,10),(10,22),(22,22)]:d.point((x,y),fill="#ffe2a1")
   else:
    d.ellipse((9,11,16,18),fill="#b6c8da");d.ellipse((14,9,22,18),fill="#b6c8da");d.rectangle((10,15,22,18),fill="#b6c8da")
    if index==1:
     for x in (12,16,20):d.line((x,20,x-1,23),fill="#71b9ff")
    else:d.polygon([(16,17),(21,17),(17,20),(20,20),(13,25),(15,21),(12,21)],fill="#ffdc6b")
  else:
   d.ellipse((9,9,23,23),outline="#bc8df6",width=2)
   hands=[(22,16),(16,10),(10,16),(16,22)]
   d.line((16,16,*hands[index]),fill="#ffdda0",width=2);d.point((16,16),fill="#ffffff")
  im.save(A/"textures/block"/(texture+".png"))
  put(A/"models/block"/(texture+".json"),{"parent":"minecraft:block/cube_bottom_top","textures":{"side":"obsidiannetwork:block/"+texture,"top":"obsidiannetwork:block/"+texture,"bottom":"obsidiannetwork:block/"+texture}})
 put(A/"blockstates"/(name+".json"),{"variants":{"mode="+str(i):{"model":"obsidiannetwork:block/"+name+"_"+str(i)} for i in range(len(modes))}})
 put(A/"models/item"/(name+".json"),{"parent":"obsidiannetwork:block/"+name+"_0"})
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 put(D/"loot_table/blocks"/(name+".json"),{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:"+name}]}]})
 put(D/"recipe"/(name+".json"),{"type":"minecraft:crafting_shaped","pattern":["IRI","DXD","IRI"],"key":{"I":"minecraft:iron_block","R":"minecraft:redstone_block","D":"minecraft:diamond","X":ingredient},"result":{"id":"obsidiannetwork:"+name,"count":1}})
 tag=R/"data/minecraft/tags/block/mineable/pickaxe.json";v=json.loads(tag.read_text("utf8"));v["values"].append("obsidiannetwork:"+name);put(tag,v)
 for loc in ("en_us","de_de"):
  p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["block.obsidiannetwork."+name]=label;put(p,v)
print("V179_NO_TICK_WORLD_CONTROLLERS_PASS")
