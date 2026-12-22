#!/usr/bin/env python3
"""Independent governance verifier (standalone entry point).

Verifies CAIN-42 RSI-X governance ledger, receipts, and trust roots.
Does NOT import the primary RSI-X scoring/evaluation implementation.
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from governance.verifier import main
if __name__ == "__main__":
    raise SystemExit(main())
