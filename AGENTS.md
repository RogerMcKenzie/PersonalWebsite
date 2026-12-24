# Roger McKenzie's personal website

Shared instructions for every AI tool (Codex, Antigravity, Claude Code, Cursor and others). Keep them here, not in tool-specific files. `README.md` covers the architecture, local commands and file map; read it first.

## Picking up and handing off

- Start with `git fetch`, `git status` and `git log --oneline -10 --all`. Uncommitted changes belong to whoever worked last: keep them.
- Work on a branch, never directly on `main`. A push or merge to `main` publishes to rogermckz.com and rogermckz.dev, so get Roger's approval first.
- Before stopping, tell Roger what is unfinished. If he approves a commit, put what is done and what is left in its message so the next tool can continue.
- Two tools working at once need separate branches and separate `git worktree` folders.

## Before calling a change done

Run `npm ci` once, then `npm run build`, `npm run check` and every `test:*` script in `package.json`. Update asset query versions when changing runtime files or the model.

## Design

The site is a camera (Sony ZV-E10) whose LCD shows the website. Aim for a personal site that is easy to use and also reads as a camera. Neither side should win. Get Roger's approval on a design before changing `site/`.

### Don't make it look AI-generated

Never use any of these:

1. Tags, pills or badges
2. Italics for emphasis, unless a word truly needs it
3. Instrument Serif, or any serif chosen just to look "editorial"
4. Negative letter spacing on headlines
5. UI that is more detailed than it needs to be (fake readouts, fake data, decorative controls)
6. A divider between every row or section. Group with spacing instead
7. Shades and opacities of a colour used to make a palette. Pick a few solid colours
8. Containers with borders around content
9. Overly detailed diagrams
10. Wordy or repeated text
11. Code-style breadcrumbs (`Work > Project`, `~/about`, file paths)
12. Section numbering (01, 02, 03)
13. Eyebrows (small labels above a headline)
14. Dithering
15. ASCII images
16. Squircles
17. Monospace fonts used for decoration
18. ALL CAPS subtitles
19. Gradient backgrounds
20. Periods at the end of titles

#### Avoid looking like Claude

No terracotta, coral or orange accent; no warm off-white "parchment" backgrounds; no IBM Plex, JetBrains Mono or Inter combination; no star or sparkle icons. Take the accent from the camera itself: the red of the movie ring and tally lamp.

### How to fix AI-looking design

1. Delete filler badges
2. Drop labels that repeat what's already obvious
3. Remove italics from random words
4. Use mono only where it's needed (camera readouts at most). Use tabular numbers everywhere else
5. Work from one small design system: one typeface family, one accent, a fixed type and spacing scale
6. Show the real work: Roger's photos, real app screenshots, his portrait
7. Make the main thing large
8. Group with spacing, not lines or boxes
9. Write specific headlines ("Apps I've built", not "Work")
10. Make the main action stand out (email, open a project)
11. Use one accent colour, only for the current selection or the main action
12. Keep icons consistent: one set, one stroke width
13. Remove decoration
14. Inner radius = outer radius − padding
15. Keep text contrast at 4.5:1 or better
16. Wrap headlines on purpose. No widows (a lone word on the last line)
17. Align by eye, not just by pixels (optical centre)
18. Use tabular numbers for counts, dates and readouts
19. Add loading states (photos, résumé embed, 3D model)
20. Animate only to give useful feedback

### Animation

- Entrances ease out. Moves within the screen ease in and out.
- Dropdowns and the menu: 150–250ms. Exits about 20% shorter than entrances.
- Popovers start at scale 0.95 and grow from the button that opened them. They close back into it.
- Pressed buttons scale to 0.97. No bounce on everyday UI.
- Stagger list rows by about 30ms. Let details settle slightly after the main element.
- Overlap the old and new states (crossfade), never blank in between. Crossfade icons with a slight blur.
- Use masks for reveals and colour changes. Move objects along arcs, not straight diagonals.
- Don't animate while a control is being held or dragged. Every animation must be interruptible.
- Rubber-band when a drag or scroll goes past the end (photo slideshow, wheel).
- Use a shared element transition when an item moves between views (thumbnail → slideshow photo).
- A short pulse confirms success (e.g. email copied).
- Respect `prefers-reduced-motion`: replace movement with a plain fade or an instant change.

### UX principles

- Bigger hit areas, at least 44×44px touch targets (Fitts's law).
- Few choices at a time (Hick's law); keep groups to about 5–7 items (Miller's law).
- Work like other websites do (Jakob's law): visible nav, links that look like links.
- Respond in under 400ms (Doherty threshold); use optimistic updates and loading states.
- Accept input in any reasonable form (Postel's law): click, touch, keyboard, wheel, swipe.
- Put the most-used things closest at hand (frequency of use).
- Give the focus to one thing per screen (staging). Hide detail until it's asked for (progressive disclosure).
- Avoid layout shift. Respect safe areas on phones. Keep line length around 45–75 characters.
- The 3D camera body should feel solid: anticipation before a turn, follow-through when it settles.
