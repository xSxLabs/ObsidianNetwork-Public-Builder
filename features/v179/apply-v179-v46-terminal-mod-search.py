#!/usr/bin/env python3
"""JEI-style namespace and display-mod-name search for both storage terminals.
No dependency on JEI, no item decoding for a pure mod query, no tick hooks."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"core/TerminalQuery.java";s=p.read_text("utf8")
# Replace only the existing @ branch. All normal/metadata filtering and sort
# modes remain unchanged, including the cached TerminalScreenModel view.
m=re.search(r'if\s*\(\s*(\w+)\.startsWith\("@"\)\s*\)\s*\{',s)
assert m, "TerminalQuery @ branch missing"
q=m.group(1);a=m.start();b=m.end();depth=1
while depth:
 if s[b]=="{":depth+=1
 if s[b]=="}":depth-=1
 b+=1
old=s[a:b]
assert "namespace(" in old and "contains(" in old,old
# The decompiled method has ItemKey as its first parameter.
sig=re.search(r'private\s+static\s+boolean\s+matches\(\s*ItemKey\s+(\w+)\s*,\s*String\s+\w+\s*\)',s)
assert sig,s[:1000]
key=sig.group(1)
s=s[:a]+f'if ({q}.startsWith("@")) {{ return xsxModQuery({key}, {q}.substring(1)); }}'+s[b:]
i=s.index("private static String namespace(")
s=s[:i]+r'''
   // Only one entry per mod namespace, immutable after mod loading.
   private static final java.util.Map<String,String> xsxModNames=new java.util.concurrent.ConcurrentHashMap<>();
   private static String xsxCompactMod(String value){
      String lower=value.toLowerCase(java.util.Locale.ROOT);
      StringBuilder b=new StringBuilder(lower.length());
      for(int i=0;i<lower.length();i++){
         char c=lower.charAt(i);
         if(Character.isLetterOrDigit(c))b.append(c);
      }
      return b.toString();
   }
   private static String xsxDisplayMod(String id){
      if(id.equals("minecraft"))return "minecraft";
      return xsxModNames.computeIfAbsent(id,k->{
         try{
            return net.neoforged.fml.ModList.get().getModContainerById(k)
               .map(c->xsxCompactMod(c.getModInfo().getDisplayName()))
               .orElse(xsxCompactMod(k));
         }catch(RuntimeException e){return xsxCompactMod(k);}
      });
   }
   private static boolean xsxModMatches(String id,String display,String query){
      String compact=xsxCompactMod(query);
      return compact.isEmpty()||id.contains(compact)||display.contains(compact);
   }
   private static boolean xsxModQuery(ItemKey key,String query){
      String id=namespace(key.itemId().toLowerCase(java.util.Locale.ROOT));
      String compact=xsxCompactMod(id),display=xsxDisplayMod(id);
      String q=query.trim();
      // Full display name (including spaces), ID or partial name.
      if(xsxModMatches(compact,display,q))return true;
      // Optional quoted name and ordinary item query, e.g. @"Create Adapted" brass.
      if(q.startsWith("\"")){
         int end=q.indexOf('"',1);
         if(end<0)return false;
         String rest=q.substring(end+1).trim();
         return xsxModMatches(compact,display,q.substring(1,end))&&(rest.isEmpty()||matches(key,rest));
      }
      // Also accept an unquoted mod prefix followed by an ordinary item name.
      // Prefer the longest matching mod-name prefix.
      for(int end=q.lastIndexOf(' ');end>0;end=q.lastIndexOf(' ',end-1)){
         if(xsxModMatches(compact,display,q.substring(0,end)))
            return matches(key,q.substring(end+1).trim());
      }
      return false;
   }
'''+s[i:]
p.write_text(s,"utf8")
p=J/"build103/Build103GameTests.java";s=p.read_text("utf8")
def once(a,b):
 global s
 assert s.count(a)==1,(a[:180],s.count(a))
 s=s.replace(a,b,1)
# The earlier projectile test must measure the full worn suit, not a single
# chestplate. Retain its exact 3000 FE debit and cooldown assertions.
once("long before=dev.obsidiannetwork.core.EnergyTool.energy(chest);",
"""long[] savedSuit46=new long[slots.length];
                    for(int k46=0;k46<slots.length;k46++)savedSuit46[k46]=dev.obsidiannetwork.core.EnergyTool.energy(player.getItemBySlot(slots[k46]));
                    long before=dev.obsidiannetwork.powerarmor.V46SuitEnergy.total(player);""")
assert s.count("dev.obsidiannetwork.core.EnergyTool.energy(chest)==before-3000L")==3
s=s.replace("dev.obsidiannetwork.core.EnergyTool.energy(chest)==before-3000L","dev.obsidiannetwork.powerarmor.V46SuitEnergy.total(player)==before-3000L")
once('                      "B717 FE must be charged exactly once per spawned projectile");',r'''                      "B717 FE must be charged exactly once per spawned projectile");
                    long total46=dev.obsidiannetwork.powerarmor.V46SuitEnergy.total(player);
                    long cap46=dev.obsidiannetwork.powerarmor.V46SuitEnergy.capacity(player);
                    for(var slot46:slots){
                      var piece46=player.getItemBySlot(slot46);
                      double expected46=(double)total46*dev.obsidiannetwork.core.EnergyTool.capacity(piece46)/cap46;
                      check(Math.abs(dev.obsidiannetwork.core.EnergyTool.energy(piece46)-expected46)<=1.01,
                        "V46 worn armor FE not proportional");
                    }
                    System.out.println("V46_SUIT_POOL_EXACT_DEBIT_PROPORTIONAL_PASS");''')
once('                    dev.obsidiannetwork.core.EnergyTool.setEnergy(chest,0L);\n                    System.out.println("V176_B717_REAL_BULLET_FE_LOOTING PASS "+',
'''                    for(int k46=0;k46<slots.length;k46++)dev.obsidiannetwork.core.EnergyTool.setEnergy(player.getItemBySlot(slots[k46]),savedSuit46[k46]);
                    dev.obsidiannetwork.core.EnergyTool.setEnergy(chest,0L);
                    System.out.println("V176_B717_REAL_BULLET_FE_LOOTING PASS "+''')
a='System.out.println("V46_TOTEM_64K_MIXED_DRIVE_PASS");'
once(a,a+r'''
                        {
                          var modSearch46=java.util.Map.of(
                            dev.obsidiannetwork.core.ItemKey.simple("obsidiannetwork:storage_drive"),1L,
                            dev.obsidiannetwork.core.ItemKey.simple("obsidiannetwork:network_controller"),1L,
                            dev.obsidiannetwork.core.ItemKey.simple("minecraft:obsidiannetwork_example"),1L,
                            dev.obsidiannetwork.core.ItemKey.simple("minecraft:iron_ingot"),1L);
                          var sort46=dev.obsidiannetwork.core.TerminalQuery.Sort.NAME_ASC;
                          String name46=net.neoforged.fml.ModList.get().getModContainerById("obsidiannetwork").orElseThrow().getModInfo().getDisplayName();
                          if(dev.obsidiannetwork.core.TerminalQuery.apply(modSearch46,"@"+name46,sort46).size()!=2||
                             dev.obsidiannetwork.core.TerminalQuery.apply(modSearch46,"@obsidiannetwork",sort46).size()!=2||
                             dev.obsidiannetwork.core.TerminalQuery.apply(modSearch46,"@minecraft",sort46).size()!=2||
                             dev.obsidiannetwork.core.TerminalQuery.apply(modSearch46,"@obsidiannetwork storage",sort46).size()!=1)
                            throw new IllegalStateException("V46 terminal mod search namespace/display name/combined query");
                          System.out.println("V46_TERMINAL_JEI_STYLE_MOD_SEARCH_PASS");
                        }
''')
p.write_text(s,"utf8")
print("V46_TERMINAL_MOD_NAME_SEARCH_AND_SUIT_POOL_TEST_SOURCE_PASS")
