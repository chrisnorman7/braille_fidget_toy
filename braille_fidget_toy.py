from dataclasses import dataclass
from typing import Literal, cast

import cadquery as cq

BrailleCell = tuple[bool, bool, bool]
"""The type of a braille cell.

The 3 bools correspond to dots 1, 2, and 3 respectively.
"""


@dataclass(frozen=True)
class BrailleFidgetToy:
    """A braille fidget toy.

    This toy is made up of `sections` octagons, with varying configurations of braille dots depending from their faces.
    """

    sections: int = 28
    """The number of sections this toy has."""

    section_distance: float = 0.5
    """How much space to leave between each section."""

    dot_radius: float = 1.5
    """The radius of each dot."""

    dot_type: Literal["cylinder", "sphere"] = "sphere"
    """Whether to model each braille dot as a cylinder or a sphere."""

    dot_padding: float = 1
    """The amount of distance between each dot."""

    section_padding: float = 0.5
    """How much to pad the thickness of each section."""

    @property
    def face_length(self) -> float:
        """Return the length of each face of the octagons."""
        return ((self.dot_padding + (self.dot_radius * 2)) * 3) + self.dot_padding

    @property
    def section_thickness(self) -> float:
        """The thickness of each section."""
        return self.section_padding * 2 + self.dot_radius * 2

    @property
    def join_part_thickness(self) -> float:
        """How wide to make the void and shaft in the section joins."""
        return self.section_thickness / 3

    @property
    def void_radius(self) -> float:
        """The radius of the void in the section joins."""
        return self.face_length / 4

    @property
    def shaft_radius(self) -> float:
        """The radius of the shaft that leads to the void in the section joins."""
        return self.void_radius / 2

    @property
    def join_padding(self) -> float:
        """The difference between the male and female parts of the join."""
        return 0.2

    def get_octagon(self) -> cq.Workplane:
        """Return a single octagon.

        The octagon will be extruded to `section_thickness` and remain centred in y.
        """
        face_length = self.face_length
        half_face_length = face_length / 2
        workplane = (
            cq.Workplane("XZ")
            .moveTo(half_face_length, face_length)
            .lineTo(face_length, half_face_length)
            .lineTo(face_length, -half_face_length)
            .lineTo(half_face_length, -face_length)
            .lineTo(-half_face_length, -face_length)
            .lineTo(-face_length, -half_face_length)
            .lineTo(-face_length, half_face_length)
            .lineTo(-half_face_length, face_length)
            .close()
        )
        return workplane.extrude(self.section_thickness / 2, both=True)

    def get_braille_dot(self) -> cq.Workplane:
        """Return a single braille dot.

        The dot will be centred.
        """
        workplane = cq.Workplane("XY")
        if self.dot_type == "cylinder":
            return workplane.cylinder(self.dot_radius * 2, self.dot_radius)
        elif self.dot_type == "sphere":
            return workplane.sphere(self.dot_radius)
        raise RuntimeError(f"Invalid dot type: {self.dot_type}.")

    def get_braille_dots(self, cell: BrailleCell) -> cq.Workplane | None:
        """Return a half braille cell, with dots extruded according to `dots`."""
        dot = self.get_braille_dot()
        parts: list[cq.Workplane] = []
        side_x = self.dot_padding + self.dot_radius * 2
        dot1, dot2, dot3 = cell
        if dot1:
            parts.append(dot.translate((side_x, 0, 0)))
        if dot2:
            parts.append(dot)
            if dot3:
                parts.append(dot.translate((-side_x, 0, 0)))
            if len(parts) == 0:
                return None
            shapes: map[cq.Shape] = map(lambda w: cast(cq.Shape, w.val()), parts)
            compound = cq.Compound.makeCompound(shapes)
            workplane = cq.Workplane("XY", obj=compound)
            return workplane

    def get_join(self, type: Literal["male", "female"]) -> cq.Workplane:
        """Return the join between two sections.

        If `type` is "male", then  all radii will have `join_padding` subtracted from them, and .
        """
        shaft_length: float
        shaft_radius: float
        offset: float
        void_radius: float
        void_thickness: float
        if type == "female":
            shaft_length = self.join_part_thickness * 2
            shaft_radius = self.shaft_radius
            offset = self.join_part_thickness
            void_radius = self.void_radius
            void_thickness = self.join_part_thickness
        elif type == "male":
            shaft_length = self.section_distance + self.join_part_thickness * 2
            shaft_radius = self.shaft_radius - self.join_padding
            offset = self.join_part_thickness - self.join_padding
            void_radius = self.void_radius - self.join_padding
            void_thickness = self.join_part_thickness - self.join_padding
        return (
            cq.Workplane("XZ")
            .cylinder(shaft_length, shaft_radius, centered=(True, True, False))
            .workplane(offset=offset)
            .cylinder(void_thickness, void_radius, centered=(True, True, False))
        )

    def get_section(self) -> cq.Workplane:
        """Return an entire section with dots."""
        octagon = self.get_octagon()
        cells: list[BrailleCell] = [
            (True, True, True),
            (True, False, False),
            (True, True, False),
            (True, False, True),
            (False, False, False),
            (False, True, False),
            (False, True, True),
            (False, False, True),
        ]
        if len(cells) != 8:
            raise RuntimeError(
                f"Each section must have 8 sets of dots, not {len(cells)}."
            )
        for i in range(len(cells)):
            cell = cells[i]
            rotate_y = i * 45
            dots = self.get_braille_dots(cell=cell)
            if dots is not None:
                dots = dots.translate((0, 0, self.face_length)).rotate(
                    (0, 0, 0), (0, 1, 0), rotate_y
                )
                octagon = octagon.union(dots)
        return octagon


if __name__ == "__main__":
    toy = BrailleFidgetToy()
    print(f"Part thickness: {toy.join_part_thickness}")
    print(f"Void radius: {toy.void_radius}")
    model = toy.get_join("female")
    shape = cast(cq.Shape, model.val())
    box = shape.BoundingBox()
    print(f"{box.xmin} -> {box.xmax}")
    print(f"{box.ymin} -> {box.ymax}")
    print(f"{box.zmin} -> {box.zmax}")
