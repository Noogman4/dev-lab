"""Write the AppStream catalog entry for a locally installed Debian package."""

import xml.etree.ElementTree as ET


def stage_catalog(share, metainfo, package, icon):
    component = ET.parse(metainfo).getroot()
    ET.SubElement(component, "pkgname").text = package
    ET.SubElement(component, "icon", type="stock").text = icon
    catalog = ET.Element("components", version="0.16", origin=package)
    catalog.append(component)
    ET.indent(catalog)
    path = share / "swcatalog/xml" / f"{package}.xml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.parent.parent.chmod(0o755)
    path.parent.chmod(0o755)
    ET.ElementTree(catalog).write(path, encoding="utf-8", xml_declaration=True)
    path.chmod(0o644)
