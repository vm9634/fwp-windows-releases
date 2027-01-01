# Pinned Upstream Candidate Sources (T-0002)

**Updated:** 2026-12-26  
**Method:** Untouched shallow clones (`--depth 1 --branch <tag>`) stored locally under gitignored `upstream/<repo>/` (approved by owner on `2026-12-26`). No upstream source code is committed into this repository; no upstream files have been modified.

## Local Shallow Clones (Candidate Pair A — `version-15` line)

| Component | Repository | Local Path (gitignored) | Tag | Immutable Commit SHA | License (verified file) | Python (`requires-python`) | Node (`engines.node`) |
|---|---|---|---|---|---|---|---|
| Frappe Framework | `https://github.com/frappe/frappe.git` | `upstream/frappe/` | `v15.132.1` | `bbf0eab21ae92782fca79434a4aea45627759115` | `MIT` (`LICENSE`) | `>=3.11,<3.15` | `>=18` |
| ERPNext | `https://github.com/frappe/erpnext.git` | `upstream/erpnext/` | `v15.129.5` | `208e9fd2b8e773413d5ff00c86dc39283496d8f7` | `GPL-3.0` (`license.txt`) | `>=3.10` (requires `frappe >=15.111.0,<16.0.0`) | `[Verify]` (not set in `package.json`) |
| Frappe Bench | `https://github.com/frappe/bench.git` | `upstream/bench/` | `v5.32.0` | `c4488e584c840c733d67d792f60befd9b006f4e4` | `GPL-3.0-only` (`LICENSE`) | `>=3.11` | n/a |
| India Compliance | `https://github.com/resilient-tech/india-compliance.git` | `upstream/india_compliance/` | `v15.35.0` | `a80a96d5303da08b2943d129749a615cbc347933` | `GPL-3.0` (`license.txt`) | `>=3.10` (`frappe >=15.121.1,<16.0.0`) | n/a |
| Frappe HRMS | `https://github.com/frappe/hrms.git` | `upstream/hrms/` | `v15.64.14` | `d3234063835fc4d1612ba0db2e2ce3ad7211a7b2` | `GPL-3.0` (`license.txt`) | `>=3.10` (`frappe/erpnext >=15,<16`) | n/a (uses prebuilt/optional frontend) |
| FinByz EXIM | `https://github.com/finbyz/exim.git` | `upstream/exim/` | `8a6f84d` (`version-15`) | `8a6f84d5abd2e2f703bdfbeabd5438b38359771d` | `GPL-3.0` (`license.txt`) | `>=3.10` (`frappe >=15,<=16`) | n/a |
| Frappe Payments | `https://github.com/frappe/payments.git` | `upstream/payments/` | `8eb7910` (`version-15`) | `8eb79109b71ca1420edfd83977f560d4073f4c5c` | `MIT` (`license.txt`) | `>=3.10,<3.15` (`frappe >=15,<16`) | n/a |
| Frappe Lending | `https://github.com/frappe/lending.git` | `upstream/lending/` | `7ec2bba` (`version-15`) | `7ec2bba1471d98e2e0bb08adbce39ae84c78ded9` | `GPL-3.0` (`license.txt`) | `>=3.10` (`frappe/erpnext >=15,<16`) | n/a |

## Remote Reference Candidates (Candidate Pair B — `version-16` line, NOT cloned locally)

| Component | Repository | Tag | Immutable Commit SHA | License (`pyproject.toml` / `package.json`) | Python (`requires-python`) | Node (`engines.node`) |
|---|---|---|---|---|---|---|
| Frappe Framework | `https://github.com/frappe/frappe.git` | `v16.68.0` | `1e59ebb8121933131de8bea83d58e8e6c80ac43b` | `MIT` | `>=3.14,<3.15` | `>=24` |
| ERPNext | `https://github.com/frappe/erpnext.git` | `v16.64.1` | `3eb2a9435466b6b12667f37d0ef8318ba4f0ca35` | `GPL-3.0` | `>=3.14` (requires `frappe >=16.60.0,<17.0.0`) | `[Verify]` (not set in `package.json`) |

## Restore Local Clones (New Machine)

```powershell
git clone --depth 1 --branch v15.132.1 https://github.com/frappe/frappe.git upstream/frappe
git clone --depth 1 --branch v15.129.5 https://github.com/frappe/erpnext.git upstream/erpnext
git clone --depth 1 --branch v5.32.0 https://github.com/frappe/bench.git upstream/bench
git clone --depth 1 --branch version-15 https://github.com/resilient-tech/india-compliance.git upstream/india_compliance
git clone --depth 1 --branch version-15 https://github.com/frappe/hrms.git upstream/hrms
git clone --depth 1 --branch version-15 https://github.com/finbyz/exim.git upstream/exim
git clone --depth 1 --branch version-15 https://github.com/frappe/payments.git upstream/payments
git clone --depth 1 --branch version-15 https://github.com/frappe/lending.git upstream/lending
```

## Notes
- Final version pair selection (`version-15` vs `version-16`) is intentionally deferred to **T-0006** and owner ADR approval.
- Verified workstation tooling on `2026-12-26`: `Python 3.14.7`, `Node v24.19.0`, `npm 11.17.0`, `Git 2.54.0.windows.1`.

