#!/usr/bin/env python3
"""Verify the new real wireless capacity and one-million-FE extraction with rollback."""
import os
from pathlib import Path
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/build103/Build103GameTests.java"
s=p.read_text("utf8")
assert s.count("getCapacityAsLong()==500000L")==2
s=s.replace("getCapacityAsLong()==500000L","getCapacityAsLong()==1500000L")
a='                      System.out.println("B1384_REAL_WIRELESS_500K_TX_RX_AND_ROLLBACK_PASS");'
assert s.count(a)==1
s=s.replace(a,r'''                      // Fund 1M additional FE only in a rollback probe. Check
                      // actual receiver capability, buffer and source conservation.
                      try(var rateProbe=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){
                       check(singleTx.energyHandler().insert(1000000,rateProbe)==1000000,
                         "V36_TX_ACCEPTS_1M_FE");
                       check(rxAtFirst.energyHandler().extract(1000000,rateProbe)==1000000,
                         "V36_RX_EXTRACTS_1M_FE");
                       check(singleTx.stored()==480000L&&rxAtFirst.stored()==0L,
                         "V36_1M_FE_CONSERVATION");
                      }
                      check(singleTx.stored()==480000L&&rxAtFirst.stored()==0L,
                        "V36_1M_FE_ROLLBACK");
                      System.out.println("V36_WIRELESS_1M_REAL_TRANSFER_1_5M_BUFFER_PASS");
'''+a)
p.write_text(s,"utf8")
