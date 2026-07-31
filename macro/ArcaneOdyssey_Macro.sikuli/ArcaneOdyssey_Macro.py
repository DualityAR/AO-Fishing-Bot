from sikuli import *

# --- CONFIG: your coordinates ---

# Bait Click Locations
BASE_LOC = Location(643, 289)
SWARM_LOC = Location(748, 600)
GIANT_LOC = Location(748, 622)
ARCANE_LOC = Location(748, 644)

# Fleet Management Locations
SWAP_TASK_LOC = Location(549, 674)
EXPLORE_LOC = Location(752, 232)
RECOVER_LOC = Location(759, 292)
FISHING_LOC = Location(760, 409)
HARVEST_LOC = Location(760, 305)
CONQUEST_LOC = Location(758, 373)
TRADING_LOC = Location(764, 421)
RESTOCK_LOC = Location(671, 674)
SCROLL_AMOUNT = 5
WAIT_TIME = 0.6

# Shipyard Click locations
BTN1_LOC = Location(948, 674)  # first button
SUB_LOC = Location(550, 666) # sub position
BTN2_LOC = Location(643, 289)   # second button

def explore_task(event=None):
    print("6 pressed - explore task...")
    type("5")
    wait(WAIT_TIME)
    click(BASE_LOC)
    wait(WAIT_TIME)
    hover(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    hover(EXPLORE_LOC)
    wait(WAIT_TIME)
    click(EXPLORE_LOC)

def recover_task(event=None):
    print("END pressed - recover task...")
    type("5")
    wait(WAIT_TIME)
    click(BASE_LOC)
    wait(WAIT_TIME)
    hover(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    hover(RECOVER_LOC)
    wait(WAIT_TIME)
    click(RECOVER_LOC)

def fishing_task(event=None):
    print("7 pressed - fishing task...")
    type("5")
    wait(WAIT_TIME)
    click(BASE_LOC)
    wait(WAIT_TIME)
    hover(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    hover(FISHING_LOC)
    wait(WAIT_TIME)
    click(FISHING_LOC)

def harvest_task(event=None):
    print("8 pressed - harvest task...")
    type("5")
    wait(WAIT_TIME)
    click(BASE_LOC)
    wait(WAIT_TIME)
    hover(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    hover(HARVEST_LOC)
    wait(WAIT_TIME)
    wheel(WHEEL_DOWN, SCROLL_AMOUNT)
    wait(WAIT_TIME)
    click(HARVEST_LOC)

def conquest_task(event=None):
    print("9 pressed - conquest task...")
    type("5")
    wait(WAIT_TIME)
    click(BASE_LOC)
    wait(WAIT_TIME)
    hover(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    hover(CONQUEST_LOC)
    wait(WAIT_TIME)
    wheel(WHEEL_DOWN, SCROLL_AMOUNT)
    wait(WAIT_TIME)
    click(CONQUEST_LOC)

def trading_task(event=None):
    print("0 pressed - trading task...")
    type("5")
    wait(WAIT_TIME)
    click(BASE_LOC)
    wait(WAIT_TIME)
    hover(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    click(SWAP_TASK_LOC)
    wait(WAIT_TIME)
    hover(TRADING_LOC)
    wait(WAIT_TIME)
    wheel(WHEEL_DOWN, SCROLL_AMOUNT)
    wait(WAIT_TIME)
    click(TRADING_LOC)
    
def restock_fleet(event=None):
    print("HOME pressed - restocking fleet...")
    type("5")
    wait(WAIT_TIME)
    click(BASE_LOC)
    wait(WAIT_TIME)
    hover(RESTOCK_LOC)
    wait(WAIT_TIME)
    click(RESTOCK_LOC)
    wait(WAIT_TIME)
    hover(BTN2_LOC)
    wait(WAIT_TIME)
    click(BTN2_LOC)

def go_to_swarm_position(event=None):
    print("F5 pressed – swarm option...")
    hover(SWARM_LOC)
    wait(0.01)
    click(SWARM_LOC)
    wait(0.01)
    hover(BASE_LOC)

def go_to_giant_position(event=None):
    print("F6 pressed – giant option...")
    hover(GIANT_LOC)
    wait(0.01)
    click(GIANT_LOC)
    wait(0.01)
    hover(BASE_LOC)

def go_to_arcane_position(event=None):
    print("F7 pressed – arcane option...")
    hover(ARCANE_LOC)
    wait(0.01)
    click(ARCANE_LOC)
    wait(0.01)
    hover(BASE_LOC)

# Region where "BACK TO SHIPYARD" text appears:
def run_shipyard_macro(event=None):
    # Short time after pressing F8 (optional)
    print("F8 pressed – starting macro...")
    wait(0.7)

    # STEP 1: Press Y (open UI)
    print("STEP 1: Pressing Y")
    type("y")
    wait(0.6)

    # STEP 2: Move mouse to BTN1_LOC
    print("STEP 2: Moving to first button")
    hover(BTN1_LOC)
    wait(0.6)
    click(BTN1_LOC)
    wait(0.7)

    # STEP 3: Move to SUB_LOC
    print("STEP 3: Moving to sub position")
    hover(SUB_LOC)
    wait(0.6)

    # STEP 4: Move to BTN2_LOC and click
    print("STEP 4: Moving to third button")
    hover(BTN2_LOC)
    wait(0.6)
    click(BTN2_LOC)
    wait(1.0)

    # STEP 5: Press Y again (close UI)
    print("STEP 5: Pressing Y to close UI")
    type("y")
    wait(1.0)

    print("Shipyard macro run finished.")


# Register global hotkey F8 (no modifiers) to run the macro
# Shipyard
Env.addHotkey(Key.F8, 0, run_shipyard_macro)

# Baits
Env.addHotkey(Key.F5, 0, go_to_swarm_position)
Env.addHotkey(Key.F6, 0, go_to_giant_position)
Env.addHotkey(Key.F7, 0, go_to_arcane_position)

# Tasks/Fleet Management
Env.addHotkey("6", 0, explore_task)
Env.addHotkey("7", 0, fishing_task)
Env.addHotkey("8", 0, harvest_task)
Env.addHotkey("9", 0, conquest_task)
Env.addHotkey("0", 0, trading_task)
Env.addHotkey(Key.END, 0, recover_task)
Env.addHotkey(Key.HOME, 0, restock_fleet)

# Keep the script alive so the hotkey stays active
while True:
    wait(1)