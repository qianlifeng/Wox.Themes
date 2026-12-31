# Wox Themes

A collection of illustrated [Wox](https://github.com/Wox-launcher/Wox) launcher themes. All themes use Theme Schema 3. The four migrated dynamic themes retain their IDs and declare a minimum Wox version of 2.5.5. Wox groups themes with WoxView layers or motion clips under **Dynamic**, even when the artwork is static. The animated themes require a build with v3 OuterDecoration, percentage translations, per-axis scaling, mirroring, `Triggers.Animations` and `RandomPosition.Edge` support. The version number alone does not guarantee these features. The draggable headers set only `Insets.Top`. Sunlit Ginger Cat uses four click-through edges. Wox 2.5.4 supports static image surfaces in v2.

## Sunlit Ginger Cat · 窗台大橘 · 桌面巡逻员

The kitten may nap beside the daisies, turn back after a few steps or follow a butterfly across the windowsill. Even with both paws hanging over the edge, it sometimes pulls itself back up. If it jumps down to the toolbar, the butterfly might land between its ears or lead it straight back up.

Wox picks a route at each junction and varies the pace. The kitten, butterfly and wooden perch share a clock. The paws follow the wood underfoot as the window changes width. Daisy stems bend at the rim of each pot, with the blossoms following a little later.

[Watch a 39-second patrol](themes/sunlit-ginger-cat/preview.mp4) · [See the Actions panel](themes/sunlit-ginger-cat/actions.png) · [View the standalone JSON](themes/sunlit-ginger-cat/theme.json)

![A ginger kitten looks up at a golden butterfly between two pots of daisies](themes/sunlit-ginger-cat/preview.png)

Starting a search flicks an ear and leaves one or two fading paw prints when space permits. A yarn ball trails a loose thread around the selected result after a short delay. Its position carries across row changes. A sleepy kitten peeks over the Actions header. With reduced motion the kitten rests on the upper sill. The gallery uses Wox’s macOS preview renderer with sample content, a width of 760 logical units and seed 10.

Sunlit Ginger Cat 1.6.0 requires Wox 2.5.5 or later with weighted layer `Playback`, motion `Choose`, keyframe curves, transform origins, node animation triggers and exterior edge placement. Edit the palette and components in `theme.json`. Edit [patrol.py](themes/sunlit-ginger-cat/patrol.py) for the artwork and choreography. Run `python3 themes/sunlit-ginger-cat/patrol.py` with Python 3.10 or later to regenerate only `Surfaces` and `Motion`. Run `python3 -m unittest discover -s themes/sunlit-ginger-cat` to check foot contact, grip layers, route connectivity and matching poses at every join.

## Koi & Inkstone

The top edge of the launcher is the waterline. A cinnabar koi glides out from behind the cards and turns back under them in a continuous curve. Occasionally it springs through the rim between the lotus leaves. Rings spread at takeoff. On landing, a small spray falls back into the pond. Start typing and the same design appears at the same size beneath the selected result. The fish follows one of three curves at the homepage pace. Each pass picks a direction and a position along the row. The head leads each bend, the spine follows the curve and the wake starts where the tail passed. Changing the selection moves the koi and its wake to the new row at the same point in the swim. The homepage route adapts to the window width. On Blank Page the koi keeps the same proportions and dives below the lower edge of the search box. Clear the search to rock a dew-covered leaf and send two ripples across the paper, or open Actions to see a small fish seal. Icons and album covers take on an ink wash while image previews keep their original colors.

[Watch the pond](themes/koi-and-inkstone/pond.mp4) · [Watch the homepage](themes/koi-and-inkstone/homepage.mp4) · [Watch the search animation](themes/koi-and-inkstone/preview.mp4) · [See the Actions panel](themes/koi-and-inkstone/actions.png) · [View the standalone JSON](themes/koi-and-inkstone/theme.json)

![A red and white koi swims beneath the selected result, with lotus leaves above the launcher and a sailboat in the toolbar](themes/koi-and-inkstone/preview.png)

Koi & Inkstone 1.15.0 requires a Wox build with v3 `Definitions`, `Playback.Group`, `Playback.Target` and `path-deform`. The swim sequences share the flat body, markings and forked tail. Their spines bend along the route while the left and right pectoral fins and their inner rays keep their own timing and turn response. Widget charts use the same thin, solid ink wash line for all trends. On a widgets-only homepage, three routes take the koi across the middle and lower rows. Their depth follows the window height. Each visit varies the pace and the next route must differ from the last. Blank Page keeps its shallow swim. Both layouts share 72 possible starting moments and choose the next route underwater. The head leads each bend and the tail follows. The fish, ripples, splash and two inner leaves share a clock. At takeoff the leaf on that side lifts. A ripple reaches the opposite leaf 640 ms after landing, making it rock gently. A bead of dew occasionally rolls along the large leaf and falls into the pond. The lotus opens independently and the petals move slightly out of phase. At least two ordinary circuits separate leaps. Mirrored result routes reuse the same artwork and keyframes. On results-only and mixed homepages, the selected result owns the same swim as a search result. The row motion starts after 1.1 seconds and keeps its phase across selection changes. Focusing a widget on a mixed page leaves the fish hidden until a result is selected again. Typing or composing text hides the background koi immediately, even mid-jump. Clearing the query restores the appropriate layout without a transition. With reduced motion, the lotus leaves, bud and seal remain still and the fish disappears. The gallery uses sample cards and results rendered offscreen on macOS.

To adjust the swimming motion, edit [swim.py](themes/koi-and-inkstone/swim.py) and run `python3 themes/koi-and-inkstone/swim.py` before packaging. The script generates the selected-row motion clips, the App background and the matching jump above the window. Run `python3 -m unittest discover -s themes/koi-and-inkstone` to check the turns, depth and route changes. All artwork and animation live in the standalone JSON.

## Inkleaf · 墨页

A static e-paper theme with fine paper grain and white type on ink-black selections. The entire launcher uses grayscale, including homepage widgets, app icons, artwork and previews. Charts use a thin, solid gray line for both gains and losses. A pixel lake and mountain range make room as you type. Open Actions to find a ribbon bookmark.

[See the Actions panel](themes/inkleaf/actions.png) · [View the standalone JSON](themes/inkleaf/theme.json)

![Inkleaf with a dithered mountain lake and a reverse-type selection](themes/inkleaf/preview.png)

Inkleaf 1.3.1 requires a Wox build with Theme Schema 3. It keeps the original theme ID. Global grayscale comes from `Effects.Default.Saturation` set to zero. The gallery images show the earlier design.

The illustration is static and embedded in the JSON. To redraw the lake, edit [landscape.py](themes/inkleaf/landscape.py) and run `python3 themes/inkleaf/landscape.py` before packaging.

### Inkleaf · Ink Dragon · 墨页游龙

This separate [animation example](themes/inkleaf-v3/theme.json) has its own theme ID. The original Inkleaf remains static. It requires a build with v3 motion support.

![A silver dragon passes in front of the selected row, vanishes behind it and returns](themes/inkleaf-v3/preview.gif)

The preview uses the macOS offscreen renderer, a sample result and approximate text measurement. The package contains only the theme document. The grain and lake remain static. Starting a search sends a glint around the query box and then the toolbar. Changing the selection moves the dragon to the new row without resetting its phase. Its visible segments pass below the text. Change `Motion.Clips.Dragon.Path.FrontLayer` to `AboveContent` to let it cover the text or set `Kind` to `Contour` to trace the rounded edge.

`Effects.Default.Saturation` is zero across the launcher. The theme uses solid positive and dashed negative lines for charts with semantic colors. An explicit color with no semantic information keeps the common line style. The native macOS grayscale pass runs only when there are no conflicting color requests. Native subviews and effects on other systems still need device testing.

To reproduce the development package, start in this repository with the updated Wox checkout alongside it. The checker runs Wox's parser, validates drawings and assets, and checks v3 themes across platform targets. For a published v2 source, it also compares effective styles with an explicit v3 conversion in `dist/converted`. Converted copies retain the original IDs.

```sh
(cd ../Wox/wox.core && go run -tags 'sqlite_fts5,wox_automation' ../../Wox.Themes/tools/themecheck.go ../../Wox.Themes/themes/*/theme.json)
python3 themes/inkleaf-v3/dragon.py
python3 package.py inkleaf-v3
(cd ../Wox/wox.core && go run -tags 'sqlite_fts5,wox_automation' ../../Wox.Themes/tools/themecheck.go ../../Wox.Themes/dist/inkleaf-v3.wox-theme)
```

## Paper Town · 纸上世界

The village sits in a 72 px strip above the search box. The paper plane and its trail follow the width of the valley. Clear the search to give the plane a lift as the windmill turns across the bridge. The search box has a smooth ivory background, while the rest of the paper keeps its grain. Each little carrier swings their legs independently as they cross the toolbar.

Open Actions to see an airmail envelope with a smiling sun on the stamp. The paper plane glides toward it once, then comes to rest.

[Watch the animation](themes/paper-town/preview.mp4) · [See the Actions panel](themes/paper-town/actions.png) · [View the standalone JSON](themes/paper-town/theme.json)

![Paper Town with paper cottages, a stone bridge, and three pencil carriers](themes/paper-town/preview.png)

Paper Town 1.4.0 requires Wox 2.5.5 or later with drawing support. The entire theme fits in one JSON document, including all animation timelines. The previews are only for this gallery.

## Dig Deep · 地下探险队

An explorer sips a hot drink beside the tent in a 64 px mountain scene. Watch the sky for a bat. Clear your search to see the miner strike a gem and the cart bounce on its springs. Open Actions to watch a crystal cart roll up to the mine lamp.

[Watch the animation](themes/dig-deep/preview.mp4) · [See the Actions panel](themes/dig-deep/actions.png) · [View the theme](themes/dig-deep/theme.json)

![Dig Deep with a sunny alpine campsite, a lantern-lit mine shaft, and a crystal cart](themes/dig-deep/preview.png)

Dig Deep 1.3.0 is a dynamic theme with vector drawings and timelines. The standalone JSON requires a Wox build with support for `drawing` items of kind `rects` (minimum version 2.5.5). The preview uses sample results and Wox icons. The sky shows your desktop. The miner and cart appear when the toolbar has room. Reduced motion keeps the scene still.

## Wox Moonwake · 月汐

A lighthouse sweeps across the bay as dolphins leap beside a sailboat. The scene fits in 72 px above the search box. Watch for shooting stars, or open Actions to see the submarine light up a shoal of fish. The turtle in the search box turns in place and dips when the search is cleared.

[Watch the animation](themes/moonwake/preview.mp4) · [See the Actions panel](themes/moonwake/actions.png) · [View the standalone JSON](themes/moonwake/theme.json)

![Moonwake with a lighthouse, a sailboat and a sea turtle in the search box](themes/moonwake/preview.png)

Wox Moonwake 1.7.0 by [Wox launcher](https://github.com/Wox-launcher/Wox) requires Wox 2.5.5 or later.

## Victoria Harbour · 维港烟花

Fireworks rise behind the Hong Kong skyline, leaving trails of sparks that fall and fade over Victoria Harbour. Their reflections spread across the water beneath each burst. A Star Ferry and red-sail junk pass the Observation Wheel on routes that adapt to the window width. The skyline rises up to 72 px above the launcher, with your desktop visible between the towers. Clear your search to launch a golden finale, or open Actions to see a miniature show.

[Watch the animation](themes/victoria-harbour/preview.mp4) · [See the Actions panel](themes/victoria-harbour/actions.png) · [View the standalone JSON](themes/victoria-harbour/theme.json)

![Victoria Harbour with Hong Kong skyline fireworks, Observation Wheel, Star Ferry and red-sail junk](themes/victoria-harbour/preview.png)

Victoria Harbour 1.3.0 requires Wox 2.5.5 or later with dynamic theme support. The entire theme fits in one standalone JSON document with no external assets. To adjust the fireworks, edit [fireworks.py](themes/victoria-harbour/fireworks.py) and run `python3 themes/victoria-harbour/fireworks.py` before packaging.

## Build and install

Run any command from the repository root with Python 3.

```sh
python3 package.py inkleaf
python3 package.py sunlit-ginger-cat
python3 package.py koi-and-inkstone
python3 package.py paper-town
python3 package.py dig-deep
python3 package.py moonwake
python3 package.py victoria-harbour
python3 package.py
```

Pass a folder name to build one theme or omit it to build them all. Open the desired `.wox-theme` file from `dist/` with Wox and choose **Install**. Image-based themes are local to each device. Keep the package to install it on another computer.

## Add a theme

Create a directory under `themes/` with a unique folder name and a new `ThemeId`. Keep that ID for future updates and increment `Version` in the theme document.

```text
themes/
  my-theme/
    theme.json
    assets/
    preview.png
    preview.mp4
```

Use paths relative to the theme directory inside `theme.json`. Only the document and PNG or JPEG files in `assets/` go into the package. Previews remain alongside the source. Publish the generated `.wox-theme` file as a release asset.
