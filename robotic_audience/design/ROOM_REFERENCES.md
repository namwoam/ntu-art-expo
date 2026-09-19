# Robotic audience — reference study

Design review: 2026-09-19. The active direction is an abstract, cinematic installation with three mechanical audience members, an open corner behind the audience, white exterior sheet panels, bowed side ribs and a suspended segmented light. These references inform original geometry and lighting; source artworks are not embedded as textures or distributed with the project.

**Latest palette decision:** bold burnt orange and charcoal. Replace blue/cyan light with amber screens, hard orange backlight, copper highlights and low warm fill. Apply reference principles of spatial layering and believable machinery in this user-selected palette.

| Artist / work | Source | Translation into this installation |
|---|---|---|
| **Ron Cobb — Nostromo bridge concept, Alien** | [Original artwork held by ScienceFictionArchives](https://www.sciencefictionarchives.com/en/collections/509/original-ron-cobb-concept-art-of-nostromo-bridge-interior-for-alien); [Pinterest discovery](https://www.pinterest.com/pin/544091198703685860/) | Reference for the retained folded operator console, exposed fasteners and accessible mechanism housings. The archive identifies the original drawing as ink, pencil and gouache. |
| **Syd Mead — Spinner cockpit and interior concepts, Blade Runner** | [American Cinematographer: interview and original illustrations](https://theasc.com/article/blade-runner-set-design/); [official career timeline](https://www.sydmead.com/timeline); [Pinterest discovery](https://www.pinterest.com/pin/9781324178821342/) | Use visible retrofits, cable terminations, replaceable robot panels and light from practical fixtures. The final scheme concentrates these details on the figures and podium; the earlier display banks have been removed. The ASC article attributes the cockpit design to Mead and describes the production's additive retrofit approach. |
| **Lebbeus Woods — High Houses, Sarajevo** | [Artist's own project account](https://lebbeuswoods.wordpress.com/2010/02/23/high-houses/) | Use visible tension members to suspend the segmented overhead fixture. Woods describes reclaimed steel beams and anchored cables. This is a compositional reference, not a structural specification for the installation. |
| **H. R. Giger — Alien environmental design** | [Artist's official Alien page](https://hrgiger.com/alien.htm); [official biography](https://www.hrgiger.com/bio.htm) | A secondary reference for repeating ribs, conduits and dense mechanical recesses. Translate that rhythm into the bowed metal ribs along the right boundary. |

These are design interpretations, not claims that the artists designed or endorsed this project. Cobb informs the operator console, Mead the visible retrofits, Woods the suspension, and Giger the rib rhythm. The user's final requests determine which elements remain.

## Pinterest spatial references

- [Reactor / control room](https://www.pinterest.com/pin/below--4996249582238685/): inspected the image; suspended screens, a central machine, layered panels and overhead infrastructure. Creator attribution could not be established from the pin, so no artist credit is inferred.
- [Industrial cable chamber](https://www.pinterest.com/pin/391320655115950658/): inspected the image; hanging loops, a strong overhead silhouette, and a concentrated illuminated zone. Used only for local visual study.
- Additional indexed pins: [machine room](https://au.pinterest.com/pin/ce3-scifi-machine-room-with-futuristic-interior-design--521432463079770227/) and [Emerson Tung industrial environment kit](https://in.pinterest.com/pin/279152876896694713/). Full pages were unavailable during retrieval; these are discovery links, not verified artwork credits or implementation sources.

## User-supplied quality reference

`another-room-reference.png` supplies the target level of material richness, layering and diorama presentation. The final room uses its depth and controlled highlights. A folded podium and three distinct robotic figures remain within a largely open floor. The former transparent L and its entire supporting frame are removed, leaving the full 3 m entrance side (−Y) and the adjacent 1.5 m left-side segment open. The wall behind the podium, the right wall and the rear half of the left wall remain opaque, with smooth white exterior faces. Floor and background rings, plants, side cabinets, machine columns, diagnostic screens, all curtains and the side bar light are retired. The overhead segmented fixture and right-side bowed ribs remain.

## Earlier material studies — inactive in the final design

| Material | Artist | Source | License | Included maps |
|---|---|---|---|---|
| Concrete Wall 009 | Charlotte Baglioni | [Poly Haven](https://polyhaven.com/a/concrete_wall_009) | CC0 | 2K diffuse, roughness, displacement JPG |
| Blue Metal Plate | Rob Tuytel | [Poly Haven](https://polyhaven.com/a/blue_metal_plate) | CC0 | 2K diffuse, roughness, displacement JPG |

Maps and API metadata are retained in `assets/polyhaven/` as earlier studies; some images remain packed in the native file. The remaining visible enclosure uses smooth painted panels; the former clear polycarbonate panels are removed. Concrete and blue plate textures are not active exterior finishes. Material source URLs and license strings are also stored on the Blender material datablocks. Public reference artworks remain external links; downloaded reference images in the ignored `.tooling/reference/` directory are excluded from the deliverable archive.

## Light as the spatial material

[Olafur Eliasson — The weather project (2003)](https://olafureliasson.net/artwork/the-weather-project-2003) informed the use of concentrated warm light and atmosphere to define space. This is a design interpretation, not a copy of the work: the final scheme uses an overhead segmented fixture with three independent response sectors, dark orange as the normal state, and a separate red resistance state. No background sun or floor ring remains.

## Native scene mapping

`scripts/robotic_audience/build_industrial_set.py` builds `COLL_INDUSTRIAL_SET` with editable meshes, curves, fonts and lights. `SET_CONSOLE_*`, `SET_SUSPENDED_RING_*`, `SET_RING_PRACTICAL_*`, `ART_ECHO_RIB_*` and `ENCLOSURE_*` identify the retained assemblies. Later `build_art_installation.py`, `finalize_art_direction.py` and `apply_enclosure_materials.py` passes retire earlier props and apply the confirmed layout; `build_resistance_variant.py` creates independent red lighting. Historical artist interpretations in the table describe the research process; side machinery and graphic screens were subsequently removed at the user's request. `SCENE_CINEMATIC` is the primary view; `SCENE_PRESENTATION_CUTAWAY` shows the spatial arrangement. The room remains 3 × 3 × 3 m.
