# Your own style LoRA

A style LoRA is a small file (44 MB for ours) that teaches the image model your game's look, so every picture comes out in the same paint and palette. The kit ships none: a style belongs to the game it was trained on. This is how we trained ours, in about two hours on an RTX 5070 Ti.

You need [ai-toolkit](https://github.com/ostris/ai-toolkit) (MIT) and the base model, which is not the distilled one the kit draws with:

```
forge.py setup train        # flux-2-klein-base-4b.safetensors, 7.8 GB
```

## 1. Gather pictures

We used 59 pictures in one consistent style: key art, scenes, and single objects on white. Mix scenes and objects, or the LoRA learns only one of them. Leave out anything in an older or different style.

## 2. Caption them

Write one caption per picture in a JSON file. Say **what is in the picture and nothing about the style**: no "painted", no "stylised". The trigger phrase will carry the style, so whatever you leave unsaid is what the LoRA learns.

```json
{
  "keyart/valley.png": "a wide valley with a stream, young trees and wildflowers, overgrown stone arches on the hill, blue sky with clouds, warm sunlight",
  "props/pump.png": "a small portable water pump, a rounded tank on four rubber feet, a piston on top, single object, three-quarter view, plain white background"
}
```

Describe a recurring character with the same words every time.

## 3. Build the dataset

```
forge.py dataset captions.json --src Art --out C:\lora\dataset --trigger "mystyle style"
```

Pick a trigger phrase that is not a real word. Each picture is flattened onto white if it is transparent, shrunk to 1536 on its long side, and saved beside a `.txt` holding `trigger, caption`. Open `dataset_check.jpg`, written next to the dataset folder, and check that nothing sits on black.

## 4. Train

Copy [training/style_lora.example.yaml](../training/style_lora.example.yaml), fill in the four paths and the trigger, then, in ai-toolkit's folder:

```
python run.py path\to\style_lora.yaml
```

The settings that worked for us: rank 16, 2,000 steps, learning rate 1e-4, batch size 1, resolutions 768 and 1024, a checkpoint and four sample pictures every 250 steps. It took 1 h 50 min with a game editor open.

## 5. Choose a checkpoint

Do not take the last one by default. Look at the sample pictures of each checkpoint. Ours was best at step 1,750; at 2,000 the main character began to distort. Write sample prompts that test what you care about: a new object on white, a landscape, your character in a new pose.

## 6. Use it

Copy the chosen `.safetensors` into ComfyUI's `models/loras` folder, restart ComfyUI, and set in `forge.toml`:

```toml
[image]
lora = "mystyle_v1.safetensors"
trigger = "mystyle style"
```

`forge.py doctor` confirms ComfyUI sees it. The trigger is added to every prompt while the LoRA is on; a job can turn it off with `"lora": ""`.
