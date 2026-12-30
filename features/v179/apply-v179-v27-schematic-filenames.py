#!/usr/bin/env python3
"""Permit ordinary schematic filenames without escaping the server import directory."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/schematic"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf8")
 assert s.count(old)==1,(rel,old,s.count(old))
 p.write_text(s.replace(old,new,1),"utf8")
edit("V177SchematicCommand.java",'StringArgumentType.word()','StringArgumentType.greedyString()')
edit("V177SchematicStore.java",r'''  if(name==null||!name.matches("[A-Za-z0-9_-]{1,100}"))
   throw new IOException("Invalid schematic name (letters, numbers, - and _ only)");
  Path directory=imports(server),file=directory.resolve(name+".schem");''',r'''  String filename=importName(name);
  Path directory=imports(server),file=directory.resolve(filename).normalize();
  if(!directory.equals(file.getParent()))throw new IOException("Invalid schematic path");''')
edit("V177SchematicStore.java"," public static Path importedFile(MinecraftServer server,String name)throws IOException{",r''' public static String importName(String name)throws IOException{
  if(name==null)throw new IOException("Missing schematic name");
  name=name.strip();
  if(name.length()>=2&&name.startsWith("\"")&&name.endsWith("\""))
   name=name.substring(1,name.length()-1).strip();
  if(name.toLowerCase(java.util.Locale.ROOT).endsWith(".schem"))
   name=name.substring(0,name.length()-6);
  if(name.isBlank()||name.length()>180||name.equals(".")||name.equals("..")
     ||name.indexOf('/')>=0||name.indexOf('\\')>=0||name.indexOf(':')>=0
     ||name.indexOf('"')>=0||name.chars().anyMatch(Character::isISOControl))
   throw new IOException("Invalid schematic filename");
  return name+".schem";
 }
 public static Path importedFile(MinecraftServer server,String name)throws IOException{''')
edit("V177SchematicCommand.java",'player.sendSystemMessage(Component.literal("Importing "+name+".schem from server xsxschematics..."));','player.sendSystemMessage(Component.literal("Importing "+source.getFileName()+" from server xsxschematics..."));')

# Real loaded-world test hook (no live file import or player inventory mutation).
p=J.parent/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
a='System.out.println("V179_V212_NANOTECH_VAULT_EXACT_ROUNDTRIP_CLASSIC_MIGRATION_PASS");'
assert s.count(a)==1
s=s.replace(a,a+r'''
       {
        var flight27=new ItemStack(net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.parse("obsidiannetwork:power_armor_chestplate")).orElseThrow());
        if(dev.obsidiannetwork.item.NetworkElytraItem.flightCost(flight27)!=1000L
           ||dev.obsidiannetwork.item.NetworkElytraItem.boostCost(flight27)!=5000L
           ||dev.obsidiannetwork.powerarmor.PowerArmorRuntime.xsxSuitDrain(false)!=40L
           ||dev.obsidiannetwork.powerarmor.PowerArmorRuntime.xsxSuitDrain(true)!=400L
           ||dev.obsidiannetwork.powerarmor.PowerArmorRuntime.NIGHT_VISION_FE_PER_5_TICKS!=100L)
         throw new IllegalStateException("v27 armor energy schedule");
        try{
         if(!dev.obsidiannetwork.schematic.V177SchematicStore.importName("iron-man's-mansion").equals("iron-man's-mansion.schem")
            ||!dev.obsidiannetwork.schematic.V177SchematicStore.importName("\"Iron Man Mansion.schem\"").equals("Iron Man Mansion.schem"))
          throw new IllegalStateException("v27 schematic filename normalization");
         for(String bad27:java.util.List.of("../other","..","a/b","a\\b","C:secret")){
          boolean rejected27=false;
          try{dev.obsidiannetwork.schematic.V177SchematicStore.importName(bad27);}
          catch(java.io.IOException expected27){rejected27=true;}
          if(!rejected27)throw new IllegalStateException("v27 schematic path escape "+bad27);
         }
        }catch(java.io.IOException ex27){throw new IllegalStateException(ex27);}
        System.out.println("V179_V27_ARMOR_ENERGY_AND_SCHEMATIC_FILENAME_PASS");
       }
''')
p.write_text(s,"utf8")
print("V179_V27_SCHEMATIC_APOSTROPHE_SPACE_SAFE_PATH_SOURCE_PASS")
