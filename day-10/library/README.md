# Mechdown library guide

The [Day 10 program](../compact.mec) uses product search to move the robots together. The [generic version](../generic.mec) supplies its own transitions and heuristic to A*.

| Module | Mech source | Offline HTML |
| --- | --- | --- |
| Graphs | [graph](https://github.com/mech-lang/mech/blob/8ed06da48bd24fc48f59160cb71000b6f9d68f2d/src/stdlib/source/graph.mec) | [graph.html](graph.html) |
| Indexed edges | [edge-index](https://github.com/mech-lang/mech/blob/8ed06da48bd24fc48f59160cb71000b6f9d68f2d/src/stdlib/source/edge-index.mec) | [edge-index.html](edge-index.html) |
| Weighted A* | [graph/search/a-star](https://github.com/mech-lang/mech/blob/8ed06da48bd24fc48f59160cb71000b6f9d68f2d/src/stdlib/source/graph/search/a-star.mec) | [a-star.html](a-star.html) |
| Product search | [graph/search/product](https://github.com/mech-lang/mech/blob/8ed06da48bd24fc48f59160cb71000b6f9d68f2d/src/stdlib/source/graph/search/product.mec) | [product.html](product.html) |
| Reductions | [reduce](https://github.com/mech-lang/mech/blob/8ed06da48bd24fc48f59160cb71000b6f9d68f2d/src/stdlib/source/reduce.mec) | [reduce.html](reduce.html) |

GitHub shows the HTML source. To read the rendered pages, open `graph.html` in a browser from a local checkout. Keep the five files together so that the navigation links work.

To rebuild the guides, run `python3 day-10/library/render.py "$MECH_ROOT"` from the repository root. Set `MECH_ROOT` to the [pinned compiler checkout](https://github.com/mech-lang/mech/tree/8ed06da48bd24fc48f59160cb71000b6f9d68f2d) with a release build of Mech. The script applies the [page template](reader.html.in) and checks every section link. Use `--out DIRECTORY` to compare fresh output with the checked-in copies.
