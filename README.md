# Go Deep for Minecraft

Go Deep blocks, sounds and textures in Minecraft 26.3 (Fabric). Unofficial fan project, vibecoded.

![Some of the blocks](new-in-1.16.png)

**[What's new](WHATS-NEW.md)**

## Install

1. Install Fabric Loader 0.20.1 or newer and Fabric API for Minecraft 26.3.
2. Put `releases/yeepmod-1.16.0.jar` in your `mods` folder and remove older versions.
3. Optional textures: put `releases/GoDeep-Textures-26.3-CTM-v6.zip` in your `resourcepacks` folder. It uses the OptiFine CTM format, which Continuity reads.

## Shaders

| Go Deep | Yeeps |
|---|---|
| ![Go Deep shader](shader/preview.png) | ![Yeeps shader](yeeps-shader/preview.png) |

Remakes of how each game looks, using colors from their files. The pictures are from a test scene, not from Minecraft.

1. Install Iris and Sodium for Minecraft 26.3.
2. Put `releases/GoDeep-Shader.zip` or `releases/Yeeps-Shader.zip` (or both) in your `shaderpacks` folder without unzipping.
3. In game: Options > Video Settings > Shader Packs, then pick one and press Apply.

## What's here

- `releases/`: the mod, the texture pack and both shaders
- `src/`: Java code added in 1.14.0. The older classes are only in the jar.
- `tools/`: scripts that converted the models and built the jar. Their file paths are from the machine that ran them, so change those first.
