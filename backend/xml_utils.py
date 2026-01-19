from typing import List, Dict, Optional, Tuple
import xml.etree.ElementTree as ET
import re

# Structural attributes that should not be duplicated in draw.io
STRUCTURAL_ATTRS = [
    "edge",
    "parent",
    "source",
    "target",
    "vertex",
    "connectable",
]

def wrap_with_mxfile(xml: str) -> str:
    """
    Wrap XML content with the full mxfile structure required by draw.io.
    """
    root_cells = '<mxCell id="0"/><mxCell id="1" parent="0"/>'

    if not xml or not xml.strip():
        return f'<mxfile><diagram name="Page-1" id="page-1"><mxGraphModel><root>{root_cells}</root></mxGraphModel></diagram></mxfile>'

    if "<mxfile" in xml:
        return xml

    if "<mxGraphModel" in xml:
        return f'<mxfile><diagram name="Page-1" id="page-1">{xml}</diagram></mxfile>'

    content = xml
    if "<root>" in xml:
        # Extract inner content from root
        match = re.search(r'<root>(.*?)</root>', xml, re.DOTALL)
        if match:
            content = match.group(1).strip()

    # Strip trailing LLM wrapper tags
    last_mx_cell_close = content.rfind("</mxCell>")
    last_self_close = content.rfind("/>")
    last_valid_end = max(last_mx_cell_close, last_self_close)

    if last_valid_end != -1:
         # Rough logic to strip trailing garbage, similar to JS version
         # JS: const endOffset = lastMxCellClose > lastSelfClose ? 9 : 2
         end_offset = 9 if last_mx_cell_close > last_self_close else 2
         suffix = content[last_valid_end + end_offset:]
         if re.match(r'^(\s*<\/[^>]+>)*\s*$', suffix):
             content = content[:last_valid_end + end_offset]

    # Remove existing root cells if present
    content = re.sub(r'<mxCell[^>]*\bid=["\']0["\'][^>]*(?:\/>|><\/mxCell>)', '', content)
    content = re.sub(r'<mxCell[^>]*\bid=["\']1["\'][^>]*(?:\/>|><\/mxCell>)', '', content)
    content = content.strip()

    return f'<mxfile><diagram name="Page-1" id="page-1"><mxGraphModel><root>{root_cells}{content}</root></mxGraphModel></diagram></mxfile>'

def apply_diagram_operations(xml_content: str, operations: List[Dict]) -> Tuple[str, List[Dict]]:
    """
    Apply diagram operations (update/add/delete) using ID-based lookup.
    Port of lib/utils.ts applyDiagramOperations.
    """
    errors = []

    # Wrap in root if not present to ensure parsing works if it's just a fragment
    # But usually xml_content should be full mxfile
    try:
        if not xml_content.strip():
             xml_content = wrap_with_mxfile("")

        # Parse XML
        # ElementTree doesn't handle multiple root elements, but mxfile is single root.
        root = ET.fromstring(xml_content)

        # Find the <root> element inside <mxGraphModel>
        # Typical structure: mxfile -> diagram -> mxGraphModel -> root
        graph_model_root = root.find(".//root")
        if graph_model_root is None:
             # Try finding direct root if structure is different
             graph_model_root = root if root.tag == 'root' else None

        if graph_model_root is None:
             return xml_content, [{"type": "general", "cellId": "", "message": "Could not find <root> element in XML"}]

        # Build map of cell IDs to elements
        cell_map = {}
        for cell in graph_model_root.findall("mxCell"):
            cell_id = cell.get("id")
            if cell_id:
                cell_map[cell_id] = cell

        for op in operations:
            op_type = op.get("operation")
            cell_id = op.get("cell_id")
            new_xml = op.get("new_xml")

            if op_type == "update":
                if cell_id not in cell_map:
                    errors.append({"type": "update", "cellId": cell_id, "message": f'Cell with id="{cell_id}" not found'})
                    continue
                if not new_xml:
                    errors.append({"type": "update", "cellId": cell_id, "message": "new_xml is required for update operation"})
                    continue

                try:
                    # new_xml should be an mxCell string. We parse it.
                    new_cell_element = ET.fromstring(new_xml)
                    if new_cell_element.tag != "mxCell":
                         errors.append({"type": "update", "cellId": cell_id, "message": "new_xml must contain an mxCell element"})
                         continue

                    new_cell_id = new_cell_element.get("id")
                    if new_cell_id != cell_id:
                         errors.append({"type": "update", "cellId": cell_id, "message": f'ID mismatch: cell_id is "{cell_id}" but new_xml has id="{new_cell_id}"'})
                         continue

                    # Replace logic: Remove old, add new (at same position is hard in ET, but order matters less for siblings usually)
                    # To preserve order, we need to find index.
                    # ET doesn't give parent ref easily unless we track it.
                    # We are operating on graph_model_root.

                    # Find index
                    existing_cell = cell_map[cell_id]
                    # list(graph_model_root) returns children
                    children = list(graph_model_root)
                    try:
                        index = children.index(existing_cell)
                        graph_model_root.remove(existing_cell)
                        graph_model_root.insert(index, new_cell_element)
                        cell_map[cell_id] = new_cell_element # Update map
                    except ValueError:
                         errors.append({"type": "update", "cellId": cell_id, "message": "Could not find cell in root children"})

                except ET.ParseError as e:
                     errors.append({"type": "update", "cellId": cell_id, "message": f"XML parse error in new_xml: {e}"})

            elif op_type == "add":
                if cell_id in cell_map:
                    errors.append({"type": "add", "cellId": cell_id, "message": f'Cell with id="{cell_id}" already exists'})
                    continue
                if not new_xml:
                    errors.append({"type": "add", "cellId": cell_id, "message": "new_xml is required for add operation"})
                    continue

                try:
                    new_cell_element = ET.fromstring(new_xml)
                    if new_cell_element.tag != "mxCell":
                         errors.append({"type": "add", "cellId": cell_id, "message": "new_xml must contain an mxCell element"})
                         continue

                    new_cell_id = new_cell_element.get("id")
                    if new_cell_id != cell_id:
                         errors.append({"type": "add", "cellId": cell_id, "message": f'ID mismatch: cell_id is "{cell_id}" but new_xml has id="{new_cell_id}"'})
                         continue

                    graph_model_root.append(new_cell_element)
                    cell_map[cell_id] = new_cell_element

                except ET.ParseError as e:
                     errors.append({"type": "add", "cellId": cell_id, "message": f"XML parse error in new_xml: {e}"})

            elif op_type == "delete":
                if cell_id in ["0", "1"]:
                    errors.append({"type": "delete", "cellId": cell_id, "message": f'Cannot delete root cell "{cell_id}"'})
                    continue

                if cell_id not in cell_map:
                    continue # Already gone, maybe cascade deleted

                # Cascade logic
                cells_to_delete = set()

                def collect_descendants(cid):
                    if cid in cells_to_delete: return
                    cells_to_delete.add(cid)

                    # Find children: parent == cid
                    for cell in graph_model_root.findall("mxCell"):
                        if cell.get("parent") == cid:
                            child_id = cell.get("id")
                            if child_id and child_id not in ["0", "1"]:
                                collect_descendants(child_id)

                collect_descendants(cell_id)

                # Find edges referencing these cells
                # Scan all cells, if source or target in cells_to_delete, add to delete
                # Repeat until stable (or just one pass usually enough for edges?)
                # JS impl: "Find edges referencing any of the cells to be deleted" and "recursively collect children of those edges"

                # Iterative approach to catch edges
                initial_set = list(cells_to_delete)
                for cid in initial_set:
                     for cell in graph_model_root.findall("mxCell"):
                          if cell.get("source") == cid or cell.get("target") == cid:
                               edge_id = cell.get("id")
                               if edge_id and edge_id not in ["0", "1"]:
                                    collect_descendants(edge_id)

                for cid in cells_to_delete:
                    if cid in cell_map:
                        cell_to_remove = cell_map[cid]
                        try:
                            graph_model_root.remove(cell_to_remove)
                            del cell_map[cid]
                        except ValueError:
                            pass # Already removed?

        return ET.tostring(root, encoding="unicode"), errors

    except ET.ParseError as e:
         return xml_content, [{"type": "general", "cellId": "", "message": f"XML parse error: {e}"}]
