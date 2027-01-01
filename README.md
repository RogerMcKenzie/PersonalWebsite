# Roger McKenzie — Personal Website

An interactive Sony ZV-E10 portfolio with projects, photographs, videos, résumé and contact information on its LCD. Desktop uses a 3D camera; phones and browsers without WebGL use the rear image and HTML controls.

## Run locally

Use Node.js 22.19 or newer. Run `npm ci`, then `npm run dev` and open http://localhost:4184. Wrangler runs the build and serves the Worker and static assets together.

`npm run build` copies the pinned Three.js runtime, GLTF loader, loader utility and license from `node_modules/three` into `site/vendor/three`. Those generated assets are ignored by Git; the browser serves them locally without a CDN.

## Validate

Run `npm run check` for JavaScript syntax and `npm run test:camera` for model budgets, LCD projection, controls, depth hit-testing and fallback behavior. Run the build first after a clean install.

Run `npm run test:agents` for the HTTP, metadata and discovery checks. The suite starts an isolated local Worker. To check a deployment, run `npm run test:agents -- https://rogermckz.com` and repeat for https://rogermckz.dev.

## Public pages and agents

Cloudflare sends the homepage and asset misses to `worker.js`. Browsers and wildcard requests get the camera. Requests that prefer `text/markdown` get the contents of `site/index.md` at the same URL, or a Markdown 404 for a missing page. Both homepage representations vary on `Accept`. Other files keep Cloudflare’s static routing and cache policy.

Keep the homepage, `site/index.md` and `site/llms.txt` in sync when projects or contact information change. The guide links to the full Markdown résumé and project list. The standalone `/about`, `/contact` and `/privacy` pages share the existing Shorts Studio stylesheet. The Organization in the homepage JSON-LD is Roger’s employer. Its [public contact details](https://theagency.jou.ufl.edu/about-us) belong to The Agency at UF. Roger’s own email is on the Person.

Use https://rogermckz.com as the canonical host on both domains. Add each indexable HTML page to `site/sitemap.xml` and change its `lastmod` date when its content changes. Camera views such as `#projects` are part of the homepage.

## Publish

Cloudflare Workers Builds watches `main`. After a push or merge, its existing `npx wrangler deploy` command runs the asset build configured in `wrangler.jsonc` and publishes `site/` to `personalwebsite`. Both https://rogermckz.com and https://rogermckz.dev serve that same Worker. Feature branches get isolated Cloudflare previews.

## Site files

- `site/index.html`: entry point and static fallback content
- `site/portfolio-views.js`: content and LCD HTML templates
- `site/app.js`: navigation, photos, video and résumé
- `site/camera3d.js`: desktop rendering, lighting and motion
- `site/camera-screen.js`: HTML projection and hit testing
- `site/camera-extras.js`: top and side controls
- `site/sd-card-swap.js`, `site/sd-cards.js`: SD card collections, the card swap and opening a card’s room
- `site/room.js`: Roger’s childhood and current rooms, seen from the middle
- `site/style.css`, `site/camera.css`, `site/lcd.css`: layout, camera and display styles
- `site/assets/`: portrait, photos, model and fallback image

The résumé loads directly from Roger’s Google Doc. Update asset query versions when changing the runtime or model.

## Mobile layout

At widths up to 1000px, `site/mobile.css` turns the actual rear camera clockwise into a vertical body, with the physical wheel and camera buttons below its LCD. The live HTML stays upright inside the rotated aperture and scrolls above the persistent navigation. Home uses the same full-bleed portrait and LCD template as desktop. Projects, Photos and Menu navigation stays visible on content screens; Menu contains About, Résumé and Contact. The hardware controls keep their menu, playback, section, home and previous/next actions; wheel input is converted back into the camera’s original coordinates. Mobile uses a separate rear render without control ink, with upright HTML labels and icons over the same buttons; desktop retains its original printed image and model. Regenerate the mobile image with `blender --background --python scripts/render-mobile-camera.py`; the script reads the shipped GLB and preserves the existing poster framing and lighting. Mobile projects expand in place, About flows in one column, and photographs retain their full framing in detail. Long content scrolls inside the LCD; photo detail opens in a phone-filling viewer. Browser Back returns from photo/video detail to the grid. Mobile Résumé shows the live Google Doc immediately in a full-page proportion viewer, followed by an Open résumé link and the Download PDF button. Content and actions scroll within the LCD above the persistent navigation; desktop retains its embedded Google Doc.

The static HTML stays visible until the app initializes, so a failed script download leaves readable content. Image space is reserved while loading, photo failures show a message, and slow résumé previews retain direct document access. Desktop camera projection is unchanged.

Browser review covered 320, 375, 390 and 430px phone widths, landscape, both sides of the 1000px breakpoint and 1440px desktop, with no horizontal overflow. Mobile starts near edge-to-edge, trimming the poster’s transparent margins instead of scaling the body down to the viewport height; lower controls stay reachable through normal page scrolling. The smaller LCD uses two rows of navigation below 356px. Project expansion, menu navigation/focus, photo detail, browser history and résumé actions were checked in the browser. Physical iOS/Android testing remains separate.

The live mobile wheel segment uses the same camera red as the desktop renderer. The Home portrait keeps its existing crop; only the outer camera is enlarged.

## Mobile entrance

On a fresh mobile page load, `site/mobile-intro.js` plays a 1.75-second rendered camera turn and crossfades into the existing LCD and controls. The H.264 clip is about 185 KB; phones still do not download Three.js or the GLB. Desktop retains its live 3D entrance. Reduced motion and data saver skip the clip entirely. Tapping, scrolling, keyboard input, a width change or hiding the page immediately restores the normal camera. Autoplay/load failures and a 1.2-second loading deadline also fall back to the still image. Section navigation does not replay the entrance.

Regenerate the clip with `blender --background --python scripts/render-mobile-intro.py` (requires ffmpeg). It shares the poster renderer’s model, lighting, red wheel material, framing and overscan. `npm run test:mobile-intro` checks lifecycle and accessibility fallbacks; browser checks cover playback, the LCD handoff, tap-to-skip, navigation and desktop isolation.

## Destination names

Home, About, Projects, Photos, Résumé and Contact are the public destination names on both layouts. `site/sections.js` supplies runtime navigation labels, section headings and inner-page titles. Static fallback copy uses the same names. Videos remains a tab under Photos; Experience remains a topic under About. Projects uses `#projects`; `#work` remains an alias, as do `#outside` → `#photos` and `#experience` → `#resume`. Aliases replace their history entry so Back still returns to the preceding page.

The desktop model and rear poster print PROJECTS and RÉSUMÉ on the existing wheel surfaces. Mobile continues to use upright HTML labels over its blank poster and entrance clip.

Regenerate the renamed wheel decal and desktop poster with `blender --background --python scripts/update-camera-labels.py` (requires ImageMagick). This appends only the replacement decal to the GLB, preserving all other model data and AO, and is safe to repeat. Its atlas helpers follow the original Blender generator; full model rebuilds should use the same PROJECTS/RÉSUMÉ legends and label version 4. Mobile assets contain no rear lettering and do not need regeneration for this change. `npm run test:sections` checks both templates, the static fallback, navigation names and legacy aliases.

## Mobile wheel selection

The mobile still has no baked red segment. An SVG arc registered to the real wheel uses the same section angles as the desktop model, so About points right, Projects down, Photos left and Résumé up after the body rotates. Screen navigation, menus, browser history and wheel input all update it. The arc tracks dragging without a transition and settles to the selected section on release; normal moves take the shortest turn and respect reduced motion. The desktop model and mobile entrance clip retain their own rendered segment. Regenerate the still with `scripts/render-mobile-camera.py`; only that render hides `Wheel_Highlight`.


## Mobile camera framing and expanded photos

The mobile camera uses a closer crop of the same rear render, optically centring the LCD while retaining the hinge, SONY wordmark and real wheel. The wheel labels sit closer to its ring. The photo contact sheet fits all four images above the persistent navigation. Short phones can still scroll the page to reach the lower hardware controls.

On phones, tapping a photograph opens a native modal over the contact sheet. `site/mobile-photo-viewer.js` expands the actual thumbnail into the full photograph and returns it to the current thumbnail when closed. The grid stays mounted, preserving its scroll position. All photos, browser Back and Escape return to the camera; browser Forward reopens the detail. Native modal focus containment and focus restoration keep keyboard navigation in the right place. Previous/next controls remain visible, horizontal swipes follow the finger, and the first and last images resist outward swipes. Pinch zoom remains available through the browser. Loading, retry, interrupted motion and reduced-motion preferences are handled without a second image library. Desktop keeps its embedded slideshow.

`npm run test:mobile-photos` exercises retry and delayed image requests, modal cleanup, transition interruption, swipe boundaries, focus restoration, reduced motion and reopening during close. Browser review covers portrait and landscape layouts, thumbnail return, swipe, arrow buttons/keys, Escape, history and crossing the desktop breakpoint. Physical iOS/Android testing remains separate.

The physical Home button carries `aria-current="page"` and a solid camera-red rim while Home is selected. Mobile and live 3D wheel segments clear in that state and return for the other sections; dragging the wheel still shows its position.

Desktop menu previews use individual portrait and sunset crops, plus a live Google Docs iframe for Résumé. The résumé iframe loads only when selected, shares the full résumé viewer’s page scaling, and is released when the menu closes. Projects includes NerveUI, Copy Cabinet, Home Server, Studio Stack, Jenna’s Recipes, ResumeMatcher and Shorts Studio. The last two open interactive GitHub Pages demos with sample data. Mobile retains its compact menu and full résumé view.

The mobile LCD is centred precisely on the viewport using its 43.92% anchor in the rotated camera image. It extends upward by 6.5% and downward by 4% of the camera width into the unused black bezels, leaving a narrow lip inside the physical frame. The hardware controls, hinge and SONY wordmark keep their existing positions.

## Combined content gallery

The gallery opens on All content, followed by Videos and Photos. All content lists YouTube videos first, then photographs. Each item keeps its original player or photo viewer, including the mobile shared transition and browser Back/Forward behavior. The grid scrolls inside the desktop LCD and mixed mobile view, and keyboard/hardware browsing reveals the selected item.

Routes `#content/all`, `#content/videos`, and `#content/photos` retain the selected filter. Legacy `#photos` and `#outside` bookmarks open photographs. The shutter opens Photos and the playback shortcut opens Videos. Add media to the `videos` and `photos` arrays in `site/portfolio-views.js`; All content updates automatically. Validate this behavior with `npm run test:content`.

Each photo also needs a 640px grid copy; `npm run test:content` fails without one: `cwebp -q 75 -resize 640 0 site/assets/photography/NAME.jpg -o site/assets/photography/thumbs/NAME.webp`.

Browsers keep `/assets/` files for a week or more (`site/_headers`). When replacing one, use a new filename or change its `?v=`.

The gallery's public name is Content across the menu, footer, mobile navigation, browser title, static fallback and physical camera wheel. The photo-only filter keeps its Photos label. Wheel label version 6 prints CONTACT / PROJECTS / CONTENT / RÉSUMÉ; regenerate it with `scripts/update-camera-labels.py`. The mobile still and entrance clip have no printed labels and do not require regeneration.

## Roger’s rooms

The Childhood and College SD cards each hold a room as well as photos: Roger’s childhood bedroom and his current room. “See my rooms” under the desktop camera lists them. Picking one turns the camera over, swaps the card and lowers the camera, leaving the visitor standing in the middle of that room. Drag or use the arrow keys to look around. Scroll vertically to look up and down, and horizontally or with Shift to turn. The card button switches rooms the same way, and “Back to the camera” or Escape brings the camera back showing that card’s photos. Browser Back returns to the page before. With reduced motion the room fades in instead. On phones, tap Rooms under Explore on the camera grip. Picking a room fades straight into it, and a one-finger drag looks around.

Selecting a room starts Gyro on compatible touch devices and requests motion access if required. Tap Gyro to turn it off or back on. `site/room-motion.js` measures changes in the direction of the phone’s rear camera so dragging still works with Gyro on. Closing the room stops the sensor listener. Use HTTPS for phone testing. Without sensor access, touch and scroll still work.

`site/sd-card-swap.js` runs the sequence and `site/room.js` draws the room behind the camera. `room.js` downloads when the card list opens and a model only when its card is picked. To add a room, set `room: true` on its card in `site/sd-cards.js` and add an entry under the same id in `room.js`.

Both rooms are modelled, lit and baked in Blender, so the site draws them without lights; `room.js` draws the closet mirror’s reflection live. Regenerate them with `/Applications/Blender.app/Contents/MacOS/Blender --background --python` followed by `scripts/build-room.py` (childhood) or `scripts/build-current-room.py` (college), then change that model’s `?v=` in `site/room.js`. Add `-- OUTPUT_DIR` to render the view toward each wall instead. Surfaces that cannot be seen from where the visitor stands are left out, so `STAND` in the script and `stand` in `room.js` must change together. `npm run test:room` checks that, along with each file’s size, triangles, furniture and unlit materials.

The College room imports the North Face and Case Logic backpacks from `scripts/backpacks/Backpacks-Web.blend`. Edit the two bag collections there. Both logos and the plush keychains use Blender geometry and procedural materials. The room build positions each collection by its root object and uses the parts’ `group` properties to simplify them for the web. The original backpack photos are kept for reference.

The College room imports the `Footwear` and `Shoe rack` collections from `scripts/shoes/Shoe-Rack.blend`. Each shoe has its own parent for placement and uses modelled details and procedural materials. The `Pocket items` collection under `Shoe rack` holds the keys, black leather wallet and closed AirPods case. The room build simplifies each pair of shoes and each tabletop item separately. The rack photo in `scripts/shoes/rack.jpg` is a visual reference only.

The posters in the current room come from Roger’s own video of his wall, with the lettering reset because the footage was soft, in `scripts/posters/`. A straight photo of each at the same 2:3 shape can replace them. The artwork is by Michael Kreiser (michaelkreiserart.com).

## Project walkthroughs

Each website in Projects has a silent, looping recording of the app. RolesAhead shows Batch review with sample applications. Shorts Studio shows “Who Stole Your Height?” from Weird Has Reasons. Both recordings use the deployed interfaces and omit external demo links. Hover or focus a thumbnail to preview one project. Opening a project plays a larger recording with a pause button beside the arrows. Home Server keeps its hardware photo. Reduced motion, data saver and unavailable playback keep the original images.

The optional `tour` field in `site/portfolio-views.js` names three H.264 MP4 files under `site/assets/projects/tours/`. Use `-d.mp4` for desktop (1280 × 576), `-m.mp4` for a separate narrow recording (about 640 × 640) and `-thumb.mp4` for the grid (480 × 216). Use a new stem when replacing cached clips. Run `npm run test:content` to verify the template and files.
