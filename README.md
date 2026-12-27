# Go Deep for Minecraft

Go Deep blocks, sounds and textures in Minecraft 26.3 (Fabric). Unofficial fan project, vibecoded.

![The Go Deep map](go-deep-map.png)

**[What's new](WHATS-NEW.md)**

## Install

1. Install Fabric Loader 0.20.1 or newer and Fabric API for Minecraft 26.3.
2. Put `releases/yeepmod-1.21.2.jar` in your `mods` folder and remove older versions.
3. Optional textures: put `releases/GoDeep-Textures-26.3-CTM-v11.zip` in your `resourcepacks` folder. It uses the OptiFine CTM format, which Continuity reads.

## Shaders

| Go Deep | Yeeps |
|---|---|
| ![Go Deep shader](shader/preview.png) | ![Yeeps shader](yeeps-shader/preview.png) |

Remakes of how each game looks, using colors from their files. The pictures are from a test scene, not from Minecraft.

1. Install Iris and Sodium for Minecraft 26.3.
2. Put `releases/GoDeep-Shader-v6.zip` or `releases/Yeeps-Shader-v3.zip` (or both) in your `shaderpacks` folder without unzipping.
3. In game: Options > Video Settings > Shader Packs, then pick one and press Apply.

## Map

The surface of Go Deep's main scene with its hub, ten 32 x 64 x 128 plots, and two layers of caves made by simulating the game's own world generation. Room coordinates are in [What's new](WHATS-NEW.md).

1. Unzip `releases/Go-Deep-Map-v6.zip` into your `saves` folder, so you get `saves/Go Deep Map v6`.
2. It needs the mod. Use the Go Deep shader too, because without it the islands in the sky are mostly hidden by fog.

The picture above is a preview with flat colors, not a Minecraft screenshot.

## What's here

- `releases/`: the mod, the texture pack, both shaders and the map
- `src/`: Java code added in 1.14.0. The older classes are only in the jar.
- `tools/`: scripts that converted the models and built the jar. Their file paths are from the machine that ran them, so change those first.
