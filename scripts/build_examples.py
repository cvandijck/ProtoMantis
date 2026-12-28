"""Write the example graphs that ship with the app: run it after changing one here."""

from typing import Any

from protomantis.app.examples import EXAMPLES_FOLDER
from protomantis.components.library import build_library
from protomantis.graph.document import build_document
from protomantis.graph.graph import Graph, Node
from protomantis.resources import get_resource_path


class ExampleBuilder:
    """Places nodes in columns, so that an example reads from left to right."""

    COLUMN_WIDTH = 230

    def __init__(self) -> None:
        self.graph = Graph()
        self._library = build_library()

    def add(
        self, component_id: str, column: float, y: float, previewed: bool = False, **values: Any
    ) -> Node:
        node = self.graph.add_node(
            component=self._library.get_component(component_id), x=column * self.COLUMN_WIDTH, y=y
        )
        node.values = values
        node.is_previewed = previewed
        return node

    def wire(self, source: Node, target: Node, target_port: str, source_port: str = '') -> None:
        self.graph.add_wire(
            source=source.id,
            source_port=source_port or source.component.outputs[0].name,
            target=target.id,
            target_port=target_port,
        )


def build_twisted_tower() -> Graph:
    """Floors stacked with a NumPy range, then twisted and tapered as one."""
    example = ExampleBuilder()
    floors = example.add('inputs.integer_slider', 0, 0, value=24, minimum=2, maximum=60)
    sides = example.add('inputs.integer_slider', 0, 120, value=5, minimum=3, maximum=12)
    angle = example.add('inputs.number_slider', 3, 210, value=120.0, minimum=-360.0, maximum=360.0)
    factor = example.add('inputs.number_slider', 4, 210, value=0.45, minimum=0.1, maximum=1.5)
    heights = example.add('inputs.series', 1, 0, step=0.25)
    polygon = example.add('geometry.polygon', 1, 150, radius=1.4)
    points = example.add('points.construct_points', 2, 0)
    slab = example.add('geometry.extrude', 2, 150, direction=[0.0, 0.0, 0.16])
    copies = example.add('geometry.copy_to_points', 3, 90)
    twist = example.add('geometry.twist', 4, 90)
    taper = example.add('geometry.taper', 5, 90, previewed=True)
    example.wire(floors, heights, 'count')
    example.wire(sides, polygon, 'sides')
    example.wire(heights, points, 'z')
    example.wire(polygon, slab, 'geometry')
    example.wire(points, copies, 'points')
    example.wire(slab, copies, 'geometry')
    example.wire(copies, twist, 'geometry')
    example.wire(angle, twist, 'angle')
    example.wire(twist, taper, 'geometry')
    example.wire(factor, taper, 'factor')
    return example.graph


def build_beads_on_a_helix() -> Graph:
    """NumPy sets the size of each bead: a list on one input gives a list of spheres."""
    example = ExampleBuilder()
    count = example.add('inputs.integer_slider', 0, 60, value=40, minimum=5, maximum=120)
    helix = example.add('points.helix_points', 1, 0, radius=1.5, height=5.0, turns=3.0)
    phases = example.add('inputs.number_range', 1, 190, end=18.85)
    waves = example.add('numpy.sin', 2, 190)
    sizes = example.add('numpy.multiply', 3, 190, x2='0.08')
    radii = example.add('numpy.add', 4, 190, x2='0.14')
    beads = example.add('geometry.sphere', 5, 60, previewed=True, resolution=20)
    line = example.add('geometry.polyline', 2, 0)
    thread = example.add('geometry.tube', 3, 0, previewed=True, radius=0.025)
    example.wire(count, helix, 'count')
    example.wire(count, phases, 'count')
    example.wire(phases, waves, 'x')
    example.wire(waves, sizes, 'x1')
    example.wire(sizes, radii, 'x1')
    example.wire(helix, beads, 'center')
    example.wire(radii, beads, 'radius')
    example.wire(helix, line, 'points')
    example.wire(line, thread, 'lines')
    return example.graph


def build_implicit_surface() -> Graph:
    """VTK classes only: sample an implicit function, contour it, and clip it with a plane."""
    example = ExampleBuilder()
    roundness = example.add('inputs.number_slider', 0, 0, value=0.6, minimum=0.1, maximum=3.0)
    function = example.add('vtk.vtkSuperquadric', 1, 0, Toroidal=True, Thickness=0.5)
    function.shown_inputs = {'PhiRoundness', 'ThetaRoundness'}
    sample = example.add('vtk.vtkSampleFunction', 2, 0, SampleDimensions=[60.0, 60.0, 60.0])
    sample.shown_inputs = {'ImplicitFunction', 'SampleDimensions'}
    contour = example.add('vtk.vtkContourFilter', 3, 0)
    contour.shown_inputs = {'input', 'ContourValues'}
    plane = example.add('vtk.vtkPlane', 3, 120, Normal=[-1.0, 1.0, 0.0])
    plane.shown_inputs = {'Normal', 'Origin'}
    clip = example.add('vtk.vtkClipPolyData', 4, 60, previewed=True)
    clip.shown_inputs = {'input', 'ClipFunction', 'InsideOut'}
    size = example.add('geometry.area_and_volume', 5, 60)
    area = example.add('inputs.panel', 6, 60)
    example.wire(roundness, function, 'PhiRoundness')
    example.wire(function, sample, 'ImplicitFunction')
    example.wire(sample, contour, 'input')
    example.wire(contour, clip, 'input')
    example.wire(plane, clip, 'ClipFunction')
    example.wire(clip, size, 'geometry')
    example.wire(size, area, 'value', source_port='area')
    return example.graph


def main() -> None:
    folder = get_resource_path(EXAMPLES_FOLDER)
    folder.mkdir(parents=True, exist_ok=True)
    for name, graph in (
        ('Twisted tower', build_twisted_tower()),
        ('Beads on a helix', build_beads_on_a_helix()),
        ('Implicit surface', build_implicit_surface()),
    ):
        document = build_document(graph=graph, name=name)
        content = document.model_dump_json(indent=2, exclude_none=True)
        (folder / f'{name}.json').write_text(f'{content}\n', encoding='utf-8')


if __name__ == '__main__':
    main()
