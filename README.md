# Izanami Lab — Global Edition (English)

Battle simulator and team/memory optimizer for **Muv-Luv Girls Garden X (Global — Johren & Erolabs PC)**, built on top of [senjyou/Izanami-Lab](https://github.com/senjyou/Izanami-Lab) with an English UI, live-server verified combat engine fixes, zero-install account sync, and a multi-mode Auto Optimizer.

## Highlights

- **1-Click Zero-Install Account Sync**
  - **Erolabs PC (`Sync Erolabs PC`)**: Reads your active session read-only directly from the running `muv_luv_girlsgardenx_cl.exe` process and fetches `/api/data/user` — **no BepInEx, no plugins, no proxy, no game files modified, no admin rights required**.
  - **Johren Web (`Sync Johren (Chrome)`)**: Connects to Chrome CDP (default port `19222`) to import your characters, levels, rarities, skills, modules, gear traits, school levels, equipment, and owned Memory Cards.
- **Multi-Mode Auto Optimizer (`Auto Optimizer` tab)**
  - **Tactical Exercise** (single-team max score)
  - **Co-op Tactic (Combined Tactical Exercise)** — full 3-team sequential optimization + joint 3-team refinement (6 team orders, cross-team swaps, reverse re-optimization)
  - **Simulation Tower** — Main Tower & all 4 Element Towers (Floors 1–550), auto-filtering owned characters by element
  - **Hard Mode Main Story** — all 660 Hard stages (`Hard 1-1` to `Hard 35-20`)
  - **6! = 720 Position Sweep** + automatic **Memory Card matching**
  - **Automatic Link Level Optimization (`Lv.1` vs `Link Lv`)** — detects strategies where keeping a bait/Guts unit at `Lv.1` outperforms `Link Lv`
  - **Early-Stop Win Rate** (default `>= 50%`) for fast Tower & Hard Story clearing
- **Live-Server Verified Combat Fixes**
  - Fixed Cover/Guard persistence across follow-up Passive Skills within the same action
  - Fixed duplicate `EnchantDamage` / `AddDamage` triggers on Covering targets during AoE attacks
  - Fixed per-hit `Grit Teeth` (`cheat_death`) consumption on multi-hit skills
  - Fixed follow-up Passive Skills skipping when the primary target is already defeated
  - Fixed enemy Active Skill slot ordering in Simulation Tower & Circle Battle v2
  - Fixed Co-op Exhaustion Crit Rate penalty, `Damage Link` targeting & score exclusion

## Quick Start (Windows)

1. Install **Python 3.10+** (check *"Add Python to PATH"* during installation).
2. Download or clone this repository.
3. Double-click **`Start-Izanami-Global-EN.cmd`**.
   - On the first launch, it automatically creates a local `.venv` and installs `requirements.txt`.
4. Sync your account:
   - **Erolabs PC**: Launch the game and enter the Home screen, then click **`Sync Erolabs PC`** in the top bar.
   - **Johren (Chrome)**: Open the game in Chrome launched with `--remote-debugging-port=19222`, then click **`Sync Johren (Chrome)`**.

## Credits

- Upstream simulator engine & data: [senjyou/Izanami-Lab](https://github.com/senjyou/Izanami-Lab)
- License: MIT (see [LICENSE](LICENSE))
