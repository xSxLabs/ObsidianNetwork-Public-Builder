#!/usr/bin/env python3
"""1M FE link throughput and 1.5M FE real buffers; preserve transaction semantics."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def change(rel,replacements):
 p=J/rel;s=p.read_text("utf8")
 for old,new in replacements:
  assert s.count(old)==1,("V36_WIRELESS_RATE_DRIFT",rel,old,s.count(old))
  s=s.replace(old,new,1)
 p.write_text(s,"utf8")
rel="blockentity/WirelessNetworkBlockEntity.java"
change(rel,[
 ("private static final int MAX_TRANSFER=320000;","private static final int MAX_TRANSFER=1000000;\n public static final int RECEIVER_TRANSFER_RATE=1000000;"),
 ("CAPACITY=500000L;","CAPACITY=1500000L;"),
 ("int remainingBudget=Math.min(MAX_TRANSFER,64000);","int remainingBudget=Math.min(MAX_TRANSFER,RECEIVER_TRANSFER_RATE);"),
 ("int request=Math.min(amount,64000);","int request=Math.min(amount,RECEIVER_TRANSFER_RATE);"),
])
s=(J/rel).read_text("utf8")
assert "CAPACITY=1500000L" in s
assert "int taken=(int)Math.min(stored,(long)requested);" in s
assert "int accepted=(int)Math.min((long)amount,CAPACITY-stored);" in s
assert "if(accepted==fromBuffer)" in s
change("client/WirelessNetworkScreen.java",[
 ("Max transfer: 64,000 FE/t","Max transfer: 1,000,000 FE/t"),
])
print("V36_WIRELESS_RECEIVER_1M_PUSH_AND_PULL_UNCAPPED_TX_1_5M_BUFFER_PASS")
