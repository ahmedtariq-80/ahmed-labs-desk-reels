# printcut - turn any picture into a printed, scissor-cut paper cut-out

Makes a transparent PNG that looks like a picture printed on white paper and cut out by hand:
printer-style colour (lifted blacks, faint banding), a white paper margin that is slightly different
on every side, an irregular scissor edge, paper grain and a thin paper edge.
The PNG has NO shadow and NO tilt: the AHMED LABS desk engine adds the lamp shadow, the lighting match,
the desk perspective and the stop-motion entry from a corner.

## Setup (once)
    python -m pip install pillow numpy
    # optional: python -m pip install opencv-python-headless   (for --subject)
    # optional: ffmpeg on your PATH                             (for --video)

## Use
    python printcut.py photo.jpg -o assets/cutouts
    python printcut.py photo.jpg --caption "THE AD"            # printed label under the picture
    python printcut.py logo.png                                # transparent PNG -> cut along its outline
    python printcut.py --video short.mp4 --at 12.5             # grab a frame, then print + cut it
    python printcut.py --batch my_pictures/ -o assets/cutouts  # a whole folder
    python printcut.py photo.jpg --subject                     # remove background, cut around the subject

Options: --mode auto|rect|contour  --margin 26  --width 520  --seed 7  --no-preview

## What you get in the output folder
- `<name>_cut.png`  the cut-out (transparent background)
- `manifest.json`   list of cut-outs with size and mode (the video engine reads this)
- `preview.png`     contact sheet on a desk-coloured background, to check the look

## Modes
- rect     whole picture, rough hand-cut rectangle (default for photos)
- contour  cut along the picture's own outline (default when the PNG has transparency)
- --subject  cuts out the background first. Uses `rembg` if installed, otherwise OpenCV GrabCut
             (rough: check the edges, or remove the background yourself and use a transparent PNG)

## Notes
- Fonts in ./fonts (Short Stack, Patrick Hand) are open-licence Google fonts; captions use them.
- Only use pictures you own or have permission to use. Do not print other creators' drawings or
  characters. Concept ads must keep the label "Concept example. Not a real client."
- Mascot rule: a cut-out has a white paper margin, which is the "sticker outline" our mascot rules forbid.
  Do not run the mascot through this tool unless you decide to allow it.
- If you post a video that uses realistic AI-made images or voices, label it as made with AI.


## Hand-lettered strips (slipgen.py)
See STRIPS.md. `python slipgen.py "PLAY" --ink black` makes a marker-on-paper strip; `--arrow` makes an arrow strip;
`--demo background.jpg --paper-ref X,Y` drops a sample set on your background.

## Grading (printcut.py)
`--grade cold`, or `--bg photo.jpg --bg-pos X,Y --paper-ref X,Y` to match a cut-out's paper colour, grain and softness to the background.
