# What's new

Newest first. New versions are tested with scripts first. The map, mod and shaders also run in the real 26.3 game, but each update may not have been tried there yet. If something breaks, send `logs/latest.log`.

## December 30, 2026: up to date with Go Deep 0.1.8, mod 1.21.4

- **To-do Board** has its new Go Deep recipe, on a tier 2 or better crafting table: 3 wood on top, then stick, wood, stick.
- **Main Research Tree** has its new Go Deep recipe, on a tier 3 or better crafting table: 4 wood on top, then stick, 2 wood, stick, with 2 glass in the middle of the bottom row.
- Both can still be made on a normal crafting table, now with logs, sticks and glass instead of recipes I made up.
- Compared every block, item, recipe, research tree and texture in 0.1.7 and 0.1.8. Nothing else the mod uses changed. The rest of 0.1.8 is the bear's ground slam and removed mobs, and the mod has no mobs.

## December 28, 2026: Go Deep fire, mod 1.21.3, textures v12

Go Deep's fire isn't a picture. It is made of small glowing cubes, so Minecraft's flames are now made of the same cubes.

### Mod 1.21.3
- **Torches, the campfire pit and all three furnaces** use Go Deep's own fire: same colours, sizes, speed and amount as the game's files.
- **The tier 3 furnace no longer burns blue.** Every furnace in Go Deep burns orange.
- Furnace flames now sit inside the furnace instead of at one corner.

### Textures v12
- **Minecraft's own fire** is redrawn with the same cubes: fire blocks, campfires, torch tips, flame particles and lava sparks.
- Soul fire uses the same cubes in blue and copper torches in green, because Go Deep has neither.
- The file name changed, so turn v12 on under Resource Packs and turn the old one off.

## December 27, 2026: ziplines show their rope, mod 1.21.2

- **The rope between zipline anchors is visible again.** Anchors did tie themselves together, but on Minecraft 26.3 the rope was saved as air.
- Ropes you already have appear when the world loads. No need to place the anchors again.
- **How they work:** a new anchor ties itself to the nearest one within 32 blocks that has a free end. Each anchor takes two ropes. To tie or untie by hand, right-click one anchor, then the other, without a block in your hand.
- Tested on a real 26.3 Fabric server.

## December 27, 2026: less repeating, textures v11, map v6

### Textures v11
- **Grass, coarse dirt, moss, tuff and mossy cobblestone** now repeat every 24 blocks instead of 12, with no spots that stand out.
- **Planks and bricks** repeat every 12 blocks instead of 4. They are the game's own planks and bricks in a new order.
- **Stone, deepslate, cobblestone, smooth stone, dirt, clay, sandstone and mycelium** lost the light and dark patches that lined up.
- The file name changed, so turn v11 on under Resource Packs and turn the old one off.

### Go Deep Map v6
- **The map's name now has a version number**, in the file, the folder and the world list. It counts the six maps released so far. The world itself is unchanged, so you don't need to download it again.

## December 27, 2026: road and roof shadows, mod 1.21.1

- **The dark triangles on wooden roads, roofs and walls are gone.** 1.21.0 fixed the newer blocks but missed the older wooden shapes: one block drew a triangle for the whole piece, so its shadows came from the wrong place. Now each block draws its own part.
- Checked by running Sodium's own shadow code on 91 older shapes, walled in on every side: 9 had hard shadow edges before, none do now.
- Blocks already in your worlds stay as they are. Just swap the jar.

## December 27, 2026: paint and turn any block, mod 1.21.0

- **Paint blocks with dye.** Right-click one of the mod's plain blocks to paint its main colour. Sneak and right-click to paint all of it.
- **Sideways and upside down.** With the debug stick, sneak and right-click to tip a block the next way up. Right-click turns it round.
- Painted and tipped blocks are real blocks: solid in the right shape, breakable, lit like everything else, and able to share a cell or sit off the grid.
- Chests, machines and doors can't be painted or tipped, because they would stop working.
- **No more jagged dark triangles** on walls, roofs, roads and floors. 8,450 faces were shaded from the wrong corners.

### For map makers
One block, `yeepmod:painted`, shows any mod block in any of 24 directions and any colours:

`/setblock ~ ~ ~ yeepmod:painted[light=0]{pieces:[{state:"yeepmod:y_1x1_straight_pipe[facing=south,part=0]",turn:16,paint:"*=e1bb51"}]}`

- `turn`: which way up (0 up, 4 down, 8 north, 12 south, 16 west, 20 east) plus 0 to 3 for the way round (south, west, north, east).
- `paint`: `from=to` colours, separated by commas. `from` is a colour in the block's picture, `main`, or `*` for everything.
- `glow:1b` makes it shine. `light` is how much it lights up around it, 0 to 15.
- `x`, `y`, `z`: how far this cell is from the object's first cell. `dx`, `dy`, `dz`: nudge off the grid.
- `tools/displays_to_blocks.py` turns display entities into these.

## December 27, 2026: 67 more Yeeps blocks, mod 1.20.0

From Yeeps 2.36, in the Yeeps tab:

- **Terrain:** 16x16x4, 16x6x4 and 8x8x4 grass rock, plus 8x8x4 bare grass rock, moon rock, fantasy rock, snow rock, sand and sand dune. The largest places 1,024 blocks at once.
- **Building:** concrete (4x4, 2x1x2, 8x4x8), canvas, climbable prison bars, barbed wire, a powered confetti cannon and a zipline pylon with flags.
- **Machines:** six tech webs, card purchase console, card challenge board, reset supply drop, loot crate loading console, wooden trading table and the military loot crate.
- **Spawners:** 16 ingredients, 7 gnomes, 6 item decorations, 3 superpowers, flag and small health pack. They are decoration: they don't spawn anything.
- **Props:** paint bucket, spray cans and wet paint sign.

## December 27, 2026: railings join up, mod 1.19.2

- **Iron post corners and ends now connect to the posts beside them.** They sat 0.16 of a block off, which left gaps.
- The same fix for iron post nibs, iron corner joints, stone wall corners and ends, and the half-width beams (0.5x1x0.5), which move up to 0.44 of a block to where Go Deep has them. Ones already placed move too.

## December 26, 2026: wheat, plot signs and item icons, mod 1.19.1

- **Wheat looks like wheat.** It uses the game's own stalk pictures instead of solid yellow sheets, and shows from every side.
- **Plot signs have their board again**, behind the number. Only the stick was showing. Worlds you already have are fixed too.
- **All 89 Go Deep items have an icon.** About half were invisible, because their models sat too far off-center.

## December 26, 2026: crash fix, mod 1.19.0

**1.17.0 and 1.18.0 crash when Minecraft 26.3 starts. Use 1.19.0 instead.**

### Fixed
- **The crash at startup.** The tests ran on Minecraft 26.2, but the mod is for 26.3, which removed the axe and hoe code it used. Everything is now built and tested against the real 26.3.
- **Five other 26.3 crashes**: opening a research tree, tilling with a hoe, the grappling arrow, guns, and dropping items when your inventory is full. Smashing pots gives loot again too.
- **Blocky lighting.** Mod blocks now use Minecraft's smooth lighting, so light fades across a wall instead of changing at each block.
- **Half-missing objects**, like a warp beacon with no top. If only the bottom piece of a tall object is placed, the rest grows back if there's room, usually within a minute or so. `brain_infuser` and `megashop` don't do this yet.

### Textures v10
- Stone, deepslate, smooth stone, cobblestone and mossy cobblestone now repeat every 12 blocks instead of every 3 or 4.

### Map
- **Empty plots have trees, bushes, flowers and rocks**, using the game's own list of plants. How many is an estimate. They stay clear of the ropes and signs.
- The new map replaces the old one, so keep your old copy if you built on it.

## December 26, 2026: research, crafting tables and the news board, mod 1.18.0

![The news board and a research tree](go-deep-research.png)

*The board and the window are previews, not Minecraft screenshots. Colored squares stand in for blocks.*

### Research
- **Right click the Main Research Tree** to open the game's Main and Colony trees: 95 things, with the game's layout, links and prices.
- You pay with **braincells**. Breaking plants and rocks and placing Go Deep blocks pays with the game's own chances, plus 100 free ones a day. The daily amount isn't in the game's files, so 100 is a guess.
- In survival you have to research something before a Go Deep crafting table makes it. In creative everything is free.
- Left out: the Avatar tree (skins and hair). The two outfits on the Colony tree can be researched but give nothing. Colony costs cash in the game, and braincells here.

### Crafting tables, furnaces, mixing table
- **Crafting tables** have the game's grid sizes: 2x3, 3x3, 4x3, 4x4 and 5x4. 114 of the game's 127 recipes work. The other 13 make things that aren't in the mod.
- Click a recipe in the list to lay it out. Ordinary Minecraft recipes work too.
- Go Deep items are now made at Go Deep tables only, not at a normal crafting table.
- **Furnaces** use the game's fuels and heat: wood 1, wheat and charcoal 2, coal 3. Each tier only takes fuel up to its own number. Iron and lead ore give nuggets, like the game.
- **The mixing table** makes black powder, gunpowder and concrete. It has one more slot than the game's, because two of those need three things.
- **Block cutters** open a stonecutter.

### News board
- The Challenges Board says **Minecraft Go Deep Mod!** and lists how to earn braincells.

## December 26, 2026: Go Deep shader v6

- **Sunny ground is darker at midday**, because builds looked lighter than in Go Deep. Sunlit grass and planks now match a real Go Deep screenshot. Shade was already right and hasn't changed.

## December 26, 2026: Go Deep items, working crates, mod 1.17.0

![The items](go-deep-items.png)

### Items
- **89 Go Deep items** in their own creative tab, "Go Deep Items", with the game's models, names and durability.
- Tools, swords, spears, club, bows and armour work like Minecraft's. The gauntlets give armour in your off hand.
- **Arrows:** stone, iron, bomb (explodes, breaks no blocks) and grappling (pulls you to where it lands).
- **Guns:** the musket fires musketballs, the assault rifle fires rifle bullets while you hold right click. Right click a magazine for 30 bullets.
- **Bombs:** right click to throw. Grenades and kegs have a fuse and **break blocks**, boomshroom bombs go off on impact and don't.
- **Others:** crafting hammers open a crafting table, the heart heals you, the tag flag moves to whoever you hit, and a skewer on a campfire toasts a marshmallow.
- 40 item recipes from the game, squeezed to fit a 3x3 table where the game's grid is wider. A stonecutter swaps Minecraft materials for Go Deep ones and back.
- Just for show: merit tokens, grenade pin and radio (it only clicks).

### Crates and storage
- **Loot crates open and drop loot**, using the game's own loot tables. They open once. In creative, click an empty one to refill it.
- The bear crate and the supply drop need their keys in survival. The key spawner gives a bear key once a minute.
- **Chests hold items**, and lids open and close. **Smart Storage** has six pages: the column you click picks the page. Its input stores what you hold and its output opens it, if they touch it.
- **Clay pots** drop the game's pot loot in survival. Sneak while breaking to keep the pot.
- Marshmallow and skewer baskets hand out their items. The keycard door needs a Green Keycard, which lasts four doors.

### Ziplines
- **Zipline anchors are joined by rope.** A new anchor ties itself to the nearest one with a free end, up to 32 blocks away, with two ropes each, like the game. Right click two anchors to tie or untie them. You can't ride them.

Worlds made with the older mod still work.

## December 26, 2026: simulated Go Deep caves, mod 1.16.4, textures v9

![The special rooms](go-deep-caves.png)

### Go Deep Map
The caves are now generated the way the game does it, using the rules in its files:
- 22 of the game's own rooms in two layers, at the game's real depths, joined doorway to doorway with its tunnel shapes.
- **No Minecraft ores.** Ores are Go Deep's blocks in small deposits, with the game's limit of each per world, like 32 copper and 3 coal.
- Pots, plants, mushrooms and lights follow each room's own settings.
- The background islands are smooth again.

| Room | Go there |
|---|---|
| Bear fight room | `/tp @s -55 35 27` |
| Frog swamp | `/tp @s -32 56 -76` |
| Parkour treasure | `/tp @s 80 48 12` |
| Key puzzle | `/tp @s 81 49 -43` |
| Shark arena | `/tp @s -16 -35 44` |
| Keycard room | `/tp @s -69 -42 -59` |
| Squid treasure | `/tp @s 78 -54 -25` |
| Mushroom caves entrance | `/tp @s 72 -35 56` |

What is not the same: the game's odds for picking rooms and its exact layout code are not in the files, so this is one possible world, not a daily map. There are no animals or bosses. Many mushroom cave doorways are up on ledges, so fly or climb. If you built on the old map, keep a copy, because this one is a new world.

### Mod 1.16.4
- **Giant mushrooms, big trees and other huge blocks** no longer stretch into long slabs.
- **Tree trunks** have their stump back, and roots sit at the game's depth.

### Textures v9
- **Planks, cobblestone, smooth stone and bricks** are at the game's exact scale. The single-block versions were zoomed in too far, which showed when connected textures were off.
- New clay and sandstone for the deposits, matched by eye.
- The file name changed, so turn v9 on under Resource Packs and turn the old one off.

## December 26, 2026: map fixes, mushroom caves, mod 1.16.3, textures v8, shaders v5 and v3

### Go Deep Map
- **Mushroom caves** from the game, about 70 blocks down, with two tunnels leading to them.
- **Less moss.** Lush cave walls are now rock with some moss on it, and full moss is only on floors.
- **Objects face the right way.** Facing now comes from the game's own data, and every object was compared with where the game has it. Most are within a quarter block, and some big ones are half a block off because Minecraft can't place between blocks.
- **Trees have their roots in the ground.**
- **Background islands are blocky** and still show at 8 render distance.
- Removed the two small floating islands at the map edges.
- **Less to draw:** about a third fewer faces from blocks and plants, which should cut lag. If you built on the old map, keep a copy, because this one is a new world.

### Mod 1.16.3
- **Lying posts float** in the middle of their block, like in Go Deep. This also moves posts you already placed.
- **Achievements board and research tree** have the game's wood colors. They were too dark and orange.
- 29 heavy plants and trees use the game's own lighter models.

### Textures v8
- **Planks, cobblestone, smooth stone and logs** were 10 to 30% too dark. They now match the game's averages.
- New moss, mossy cobblestone and mycelium. Those colors are matched by eye.

### Both shaders
- Pits and shaded spots are no longer brighter than open ground at night.

## December 26, 2026: the map, mod 1.16.2, textures v7, shader updates

![The Go Deep map](go-deep-map.png)

Shader files now have version numbers. Go Deep is v4 and Yeeps is v2.

### Go Deep Map (new)
- The hub, hills, trees and ten plots from the game's main scene, plus ten caves below.
- Plots are marked like in the game: small stakes, numbered signs and a cream rope lying on the grass. They sit between blocks, exactly where the game has them.
- The 54 background islands are the game's own models. They are display objects, so they show at 8 render distance, faded by the haze. You can't stand on them.
- To remove the stakes, rope, signs and islands: `/kill @e[tag=godeep_map]`

### Mod 1.16.2
- **The red pot explodes** when broken.
- **New blocks:** colony drill, radio tower, water refill station, flag spawner, plot stake, plot sign, plot rope and three small floating islands.
- **Better hitboxes** that follow the shape, like on the cake, drill and trees.

### Textures v7
- Deepslate is the mushroom biome's stone and tuff is the weaker stone there. The colors are matched by eye.
- Ores match the stone around them.

### Both shaders
- Distant leaves no longer look white.

### Go Deep shader v4
- Cave colors go by how far you are below the ground you last stood on, so they work in normal, superflat and custom worlds. Mushroom colors start about 72 blocks down. You can change that in the shader options.
- Water is less shiny, and nothing shines in the rain.

### Yeeps shader v2
- No more shine or sun reflection on anything.

## December 26, 2026: mod 1.16.0, textures v6, two shaders

![Some of the new blocks](new-in-1.16.png)

### Mod 1.16.0
- **1,475 more blocks**, 1,902 in this part of the mod. That is every Go Deep and Yeeps block with its own look, except the ones listed below.
- **Doors that open.** 7 from Go Deep and 33 from Yeeps, counting a wardrobe. Right-click any part.
- **Debug stick turns whole blocks.** Click to turn, sneak and click to stand beams and slabs up. It needs creative with cheats on, like normal.
- **Yeeps props rebuilt.** They were made from single pieces with the wrong colors. The spring pad has its pad, the cake is a whole cake, and the "CRT TV" is now called Camera Screen because that is what it is.
- **Quieter sounds**, evened out so none stand out.
- **Creative menu:** a Go Deep tab, a Yeeps tab, and a tab for painted Yeeps wood.
- Block ids did not change, so older worlds keep working.

Left out: blocks bigger than 128 cells or 16 blocks long (like 16x16 rocks), invisible barriers, item spawners, and copies that look the same. Yeeps' extra wood shapes come in one color, because all 38 would add over 1,000 blocks.

### Textures v6
- Grass no longer repeats every few blocks. The pattern is now 12x12 blocks and much softer.
- Dirt is redone from a Go Deep recording. It is the reddish soil right under the grass.
- Coarse dirt is the golden, deeper dirt.

### Go Deep shader
- Ground, plants, wood and stone are no longer shiny. Go Deep only makes some materials shine.
- Distant leaves no longer look white.
- Being inside a tower no longer counts as a cave.
- Torches use Go Deep's own torch color and a softer glow.
- Modded blocks are shaded on each side.
- The Nether is darker, and fog starts a little sooner.

### Yeeps shader (new)
- Always a teal evening with hill shapes and diamond stars, with bright, even light. It is a separate pack, so switch between the two in Shader Packs.

## 1.15.0 and textures v5
- Sneak to stand beams, slabs and posts up, and big blocks slide over to fit
- More wood shapes, Yeeps props, and real Go Deep block names
- Go Deep grass, dirt, rock and stone

## 1.14.1
- Fixed the crash when placing a Go Deep torch

## 1.14.0
- 50 Go Deep blocks, Go Deep sounds, working crafting tables, recipes and exploding boomshrooms
