# Next misc. models

Misc. models planned and not yet built. Same rules as the main [NEXT_MODELS.md](../NEXT_MODELS.md): delete an item once it is built, delete a section once it is empty.

Stand-alone models with no tie to a building or a room: props for gameplay, vehicles and the like. Same clean realistic style and shared palette as the rest of the library (real proportions, small bevels, real detail, no brand names or logos).

Planned elsewhere and not repeated here: box truck, delivery van, sprinter van, yard truck, forklifts and the 53 ft trailer (in the main [NEXT_MODELS.md](../NEXT_MODELS.md), Warehouse: dock and Warehouse: robots and vehicles).

## Weapons
Held items: pivot at the bottom centre, grip marked with `a.grip()` (see [README.md](README.md)), barrel or blade pointing toward -Z, sized for a Roblox character's hand.
- Pistol, semi-automatic (polymer frame)
- Revolver, six-shot, wood grips

- Double-barrel shotgun, break-action

- Lever-action rifle
- Assault rifle, modern (rail, optic, foregrip)
- Submachine gun, compact
- Sniper rifle with bipod
- Light machine gun with box magazine and bipod
- Rocket launcher, shoulder-fired tube
- Grenade, frag; smoke grenade; flashbang
- Magazines and ammo boxes (pistol, rifle, shotgun shells)
- Combat knife and sheath
- Machete
- Baseball bat, wood and aluminium
- Crowbar
- Fire axe
- Sledgehammer
- Katana with saya (scabbard)
- Longsword, medieval
- Spear
- Recurve bow, arrows and quiver
- Crossbow bolts, loose and in a quiver
- Police baton, riot shield
- Taser
- Gun case, hard shell (open and closed)
- Weapon rack, wall-mounted
- Gun safe, standing (door open and closed)

## Cars
Pivot at the bottom centre between the axles, front toward -Z. Wheels as separate parts so they can be spun or swapped (`keep=True`, one role per wheel: `WheelFL`, `WheelFR`...). Generic, unbranded bodies.
- Compact hatchback
- Mid-size sedan
- Station wagon
- Coupe, two-door sport
- Muscle car, 1970s
- Convertible (top up and down)
- SUV, mid-size
- Crossover
- Minivan with sliding doors
- Pickup truck, regular cab and crew cab
- Pickup truck, lifted off-road
- Jeep-style off-roader, open top
- Supercar, mid-engine
- Classic 1950s sedan (chrome bumpers, fins)
- Station wagon with wood panel sides
- Police cruiser (light bar, push bar)
- Taxi (roof sign)
- Ambulance
- Fire engine
- School bus
- City bus
- Limousine, stretch
- Ice cream truck
- Tow truck, flatbed and wheel-lift
- Garbage truck
- Rusted junker / abandoned car (flat tires, broken glass)
- Burned-out car shell
- Motorcycle, cruiser and sport
- Scooter / moped
- Golf cart
- ATV / quad
- Car parts: wheel and tire, spare tire, engine block, car battery, jerry can
- Car on jack stands, floor jack

---

# Mining and spelunking

Props for a mining or cave-exploring game: ore to break, crystals to harvest, the tools to do it, and the mine and cave around it. Breakable pieces come in stages (whole, cracked, broken, depleted) with the same footprint and pivot, so a script can swap one for the next. Loose pieces (ore chunks, gems, ingots) are small pickups with the pivot at the bottom centre.

## Mining: ore deposits and nodes
Rock nodes with ore showing through. Each ore in three sizes (small, medium, large) and four stages: whole, cracked, mostly mined, depleted (bare rock stub).
- Plain rock node (stone, no ore)
- Coal seam node
- Copper ore node (green-blue staining)
- Iron ore node (rust-red)
- Tin ore node
- Silver ore node
- Gold ore node (quartz with gold veins)
- Platinum ore node
- Lead / galena node (grey cubes)
- Sulfur deposit (yellow crust)
- Salt deposit (rock salt block)
- Clay deposit and gravel deposit
- Ore vein in a wall slab (flat face for cave walls, same stages)

## Mining: crystal clusters
Clusters of hexagonal crystal points on a rock base. Each colour in small, medium and large, and three stages: whole, chipped (a few points snapped off, sharp break faces), shattered (stumps and loose shards). Separate parts per point so they can glow or break one at a time.
- Quartz cluster, clear
- Amethyst cluster, purple
- Citrine cluster, yellow
- Emerald cluster, green
- Sapphire cluster, blue
- Ruby cluster, red
- Rose quartz cluster, pink
- Obsidian spikes, black glass
- Glowing cave crystal (cyan, emissive)
- Single large crystal pillar (floor and ceiling hanging)
- Geode, whole and split open (crystal-lined inside)
- Broken crystal shards, loose scatter (2 to 6 pieces)
- Crystal rubble pile

## Mining: resources and pickups
Loose items to collect, carry and sell.
- Raw ore chunks (coal, copper, iron, tin, silver, gold, platinum), 3 shapes each
- Gold nugget, small and large
- Cut gems (diamond, emerald, sapphire, ruby, amethyst), brilliant and emerald cut
- Rough uncut gem
- Ingots / bars (copper, iron, tin, silver, gold, platinum)
- Ingot stack, small pallet
- Coal lump pile
- Stone block (cut) and rubble chunk
- Ore sack, burlap (full and empty)
- Ore bucket, metal, full
- Gem pouch, leather
- Treasure chest, small, full of ore and gems
- Fossil in stone (shell, bone)

## Mining: hand tools
Held items, same rule as weapons: pivot at the bottom centre, grip marked with `a.grip()`, head pointing toward -Z.
- Pickaxe, wood handle, iron head
- Pickaxe tiers: stone, copper, iron, steel, gold, crystal-tipped
- Mattock / pick-mattock
- Shovel, round point and square
- Sledgehammer and rock hammer (geologist's pick)
- Hand chisel and mallet
- Pry bar / mine bar
- Drill, pneumatic jackleg (with air hose)
- Hand drill / brace and bit
- Gold pan
- Sieve / sluice screen
- Ore cart shovel (wide coal scoop)
- Rope coil, climbing
- Grappling hook with rope
- Climbing pick / ice axe
- Dynamite stick, bundle, and fuse coil
- Detonator plunger box with wire spool
- Tool rack, wall-mounted, with tools

## Mining: spelunking gear
- Miner's helmet with headlamp (hard hat style and vintage carbide lamp)
- Oil lantern, hanging and standing
- Carbide lamp, handheld
- Flashlight, heavy duty
- Glow stick (several colours)
- Flare, lit and unlit
- Backpack, caving, with rope strapped on
- Harness, climbing, with carabiners
- Carabiner, belay device, ascender
- Rope ladder (several lengths)
- Canteen
- Compass and map case
- Canary in a cage
- Gas detector, handheld
- First-aid tin
- Bedroll and camp stool (cave camp)
- Campfire, cave (stone ring, burnt logs)

## Mining: mine infrastructure
- Minecart, empty and full of ore
- Minecart rail, straight (8, 16), curve, junction with switch lever, end buffer stop
- Rail on slope (incline up and down)
- Mine shaft timber support frame (posts and cap beam), straight and collapsed
- Timber shoring, wall planks
- Mine tunnel entrance (portal with timber frame and sign)
- Boarded-up mine entrance
- Ladder, wood, in a vertical shaft
- Mine elevator cage with headframe
- Winch / windlass with bucket
- Ore chute and ore bin (wood)
- Rock crusher / stamp mill
- Conveyor, small, for ore
- Ventilation duct, canvas, hanging
- Air compressor, vintage
- Water pump and hose
- Mine lights on a wire string
- Hanging lantern hook on a beam
- Warning signs: danger, falling rock, explosives, no entry
- Powder magazine box (explosives crate)
- Wooden crates and barrels, mining stamp
- Workbench with vice and tools
- Smelting furnace / forge with bellows
- Anvil on a stump
- Crucible and ingot mould
- Scale, balance, for weighing ore

## Mining: cave features
Natural pieces to dress a cave. Stone in a few tones (grey, brown, dark slate) from the shared palette.
- Stalactite, small, medium, large, and cluster
- Stalagmite, same sizes
- Column (stalactite and stalagmite joined)
- Cave boulder, several shapes, and boulder cracked in half
- Rock pile / scree slope
- Rockfall blocking a tunnel (with gaps)
- Cave wall slab, rough (8, 16), and corner piece
- Cave floor tile, rough, and with puddle
- Cave ceiling slab
- Tunnel section, round and arched (straight, bend, T, end)
- Narrow crawlspace section
- Underground pool edge
- Flowstone / cave curtain on wall
- Glowing mushroom cluster
- Cave moss patch, hanging roots
- Bat (hanging and flying pose)
- Spider web, corner
- Skeleton of a lost miner (with helmet and pick)
- Bones scatter
