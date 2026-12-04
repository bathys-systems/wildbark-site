# Playbook engine

A Product file: the same for every brand. It builds a brand's web playbook from its kit and knows nothing about any one brand.

    python3 engine/playbook/build.py --kit <kit> --out <folder> --images <brand pictures> [--local-images <slide exports>]

**The brand side** is one file in the kit, `system/playbook-site.yaml`: brand details, the theme (colours checked against colour.md), the marks, the products, where the type styles live, the downloads and the chapters. Each chapter is a list of sections, and each section a list of blocks.

**Words:** a plain string lives in the manifest. `{t, src}` must match a kit file word for word. `{md, section, field}` and `{md, row, col}` read a value straight from a foundation file. The build stops on anything that doesn't resolve, and on any picture that's missing.

**Blocks:** statement, mark, marks, stairs, cards, pair, callout, hero_line, persona, rows, people, not_say, claims, tags, quote, note, button, image, posts, product_notes, logo_stage, logo_scale, logo_plates, misuse, clearspace, swatches, ramp, product_colours, contrast, faces, type_tester, type_scale, rules, grid_tool, formats_table, gallery, product_viewer, dock, product_list, buttons, accordion, running_line, ease, downloads.

**Look:** pb.css and digital.css read only CSS variables. The engine writes them from the manifest's theme, so a playbook wears its own brand.

**Proof:** a made-up test brand (Morrow, loose-leaf tea, three products, different colours, faces, radius and wordmark) built from its own kit files with no engine change, on 3 Dec 2026.

Proposed for brand-system-template (see the Wildbark kit's PROPOSED-TEMPLATE-CHANGES.md). Fonts are never bundled.

**Try it:** `python3 engine/playbook/build.py --kit engine/playbook/test-brand/kit --out /tmp/morrow/playbook --images engine/playbook/test-brand/img`, then copy the img folder to /tmp/morrow/img and open /tmp/morrow/playbook/index.html. Morrow is made up, and its wordmark is a placeholder.
