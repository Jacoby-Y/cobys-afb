# Coby's AFB: Assets for Buildings

**599 free furniture, house and movie-theater pieces for your Roblox game.** Sofas, beds, kitchens, plants, trees, fences, cinema seats, signs and popcorn carts, and walls, windows, doors and roofs that click together into a house or a theater. Everything is made in one matching style, so it all looks good together.

![A small house built from the pieces](docs/images/starter_house.jpg)

> 🤖 **AI agents and developers:** read [AGENTS.md](AGENTS.md) for the technical details.

## What's in it

| | |
|---|---|
| ![Sofas and armchairs](out/gen_upholstery/renders/overview_front.png) | ![Kitchen appliances](out/gen_kitchen_appliances/renders/overview_front.png) |
| Sofas, armchairs, a bean bag | Fridge, stove, hood, dishwasher, sink |
| ![Beds](out/gen_beds/renders/assembly_queen.png) | ![House plants](out/gen_plants/renders/overview_front.png) |
| Beds with pillows and blankets | House plants |
| ![Trees](out/gen_trees/renders/overview_front.png) | ![Swing set, umbrella and grills](out/gen_play_patio/renders/overview_front.png) |
| Trees | Backyard: swings, umbrella, grills |

There's much more: tables, chairs, lamps, bathrooms, laundry, TVs, rugs, fences, sheds, street lamps and office furniture. See the [full list](CATALOG.md).

## How to use it

**1. Download the file.** Click [AssetLibrary.rbxm](dist/AssetLibrary.rbxm), then click the **Download** button (the down-arrow icon on the right).

**2. Put it in your game.** Open your game in Roblox Studio. Drag the downloaded file onto **ServerStorage** in the Explorer panel. Everything is now in a folder called **AssetLibrary**.

**3. Use the pieces.** Open the AssetLibrary folder, find what you want (it's sorted into folders like Seating, Beds, Kitchen), and drag it into **Workspace**. Move it wherever you like.

### Want a ready-made house?

![Inside the house, seen from above](docs/images/starter_house_inside.jpg)

1. Open [starter_house.luau](examples/starter_house.luau) and copy all of the text.
2. In Studio, open the **Command Bar** (in the **View** tab; on newer Studio versions it may be under **Script**).
3. Paste the text into the command bar and press **Enter**.

A furnished little house appears in your game. You can move, delete or swap any piece in it.

## Can I use this in my game?

**Yes.** It's free, even for games that make money. You can change anything. Just keep the [license](LICENSE) file if you share the files themselves.

## Making your own models with Claude

Everything here was modelled with [Claude Code](https://claude.com/claude-code) following one set of rules for checking each model from every side before calling it done. Those rules are included as a skill: [3d-modeling](.claude/skills/3d-modeling/SKILL.md). Open this folder in Claude Code and it uses the skill on its own; to use it in your own projects, copy the `.claude/skills/3d-modeling` folder into `~/.claude/skills/`.

## Something not working?

- **The pieces look blank or grey:** the shapes are stored on Coby's Roblox account and may not load in yours yet. Please open an issue on this page and say so.
- **Can't find something:** the [full list](CATALOG.md) has every name.
