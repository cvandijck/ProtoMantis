"""Write the example graphs that ship with the app: run it after changing one here."""

from typing import Any

from protomantis.app.examples import EXAMPLES_FOLDER
from protomantis.components.library import build_library
from protomantis.graph.document import build_document
from protomantis.graph.graph import Graph, Node
from protomantis.resources import get_resource_path


class ExampleBuilder:
    """Places nodes in columns, so that an example reads from left to right."""

    COLUMN_WIDTH = 290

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
    """One VTK filter that turns, lifts and narrows a polygon."""
    example = ExampleBuilder()
    sides = example.add('inputs.integer_slider', 0, 0, value=5, minimum=3, maximum=12)
    polygon = example.add('vtk.vtkRegularPolygonSource', 1, 0, GeneratePolyline=False, Radius=1.4)
    polygon.shown_inputs = {'NumberOfSides', 'Radius'}
    floors = example.add('inputs.integer_slider', 1, 250, value=24, minimum=1, maximum=60)
    angle = example.add('inputs.number_slider', 1, 150, value=120.0, minimum=-360.0, maximum=360.0)
    narrowing = example.add('inputs.number_slider', 1, 200, value=-0.8, minimum=-1.4, maximum=1.0)
    tower = example.add('vtk.vtkRotationalExtrusionFilter', 2, 60, previewed=True, Translation=6.0)
    tower.shown_inputs = {'input', 'Angle', 'DeltaRadius', 'Resolution', 'Translation'}
    example.wire(sides, polygon, 'NumberOfSides')
    example.wire(polygon, tower, 'input')
    example.wire(floors, tower, 'Resolution')
    example.wire(angle, tower, 'Angle')
    example.wire(narrowing, tower, 'DeltaRadius')
    return example.graph


def build_beads_on_a_helix() -> Graph:
    """NumPy makes the points and sizes: a list on one input gives a list of spheres."""
    example = ExampleBuilder()
    count = example.add('inputs.integer_slider', 0, 100, value=40, minimum=5, maximum=120)
    angles = example.add('numpy.linspace', 1, 100, start='0', stop='18.85')
    angles.shown_inputs = {'start', 'stop', 'num'}
    x = example.add('numpy.cos', 2, 0)
    y = example.add('numpy.sin', 2, 90)
    z = example.add('numpy.multiply', 2, 180, x2='0.25')
    points = example.add('numpy.column_stack', 3, 120)
    sizes = example.add('numpy.multiply', 3, 0, x2='0.06')
    radii = example.add('numpy.add', 4, 0, x2='0.12')
    beads = example.add(
        'vtk.vtkSphereSource', 5, 0, previewed=True, ThetaResolution=20, PhiResolution=20
    )
    beads.shown_inputs = {'Center', 'Radius'}
    line = example.add('vtk.vtkLineSource', 4, 130)
    line.shown_inputs = {'Points'}
    thread = example.add('vtk.vtkTubeFilter', 5, 140, previewed=True, Radius=0.025, NumberOfSides=8)
    thread.shown_inputs = {'input', 'Radius'}
    example.wire(count, angles, 'num')
    for coordinate in (x, y):
        example.wire(angles, coordinate, 'x')
    example.wire(angles, z, 'x1')
    # The order of the wires is the order of the columns
    for coordinate in (x, y, z):
        example.wire(coordinate, points, 'tup')
    example.wire(x, sizes, 'x1')
    example.wire(sizes, radii, 'x1')
    example.wire(points, beads, 'Center')
    example.wire(radii, beads, 'Radius')
    example.wire(points, line, 'Points')
    example.wire(line, thread, 'input')
    return example.graph


def build_implicit_surface() -> Graph:
    """Sample an implicit function, contour it, and clip it with a plane."""
    example = ExampleBuilder()
    roundness = example.add('inputs.number_slider', 0, 0, value=0.6, minimum=0.1, maximum=3.0)
    function = example.add('vtk.vtkSuperquadric', 1, 0, Toroidal=True, Thickness=0.5)
    function.shown_inputs = {'PhiRoundness', 'ThetaRoundness'}
    sample = example.add('vtk.vtkSampleFunction', 2, 0, SampleDimensions=[60.0, 60.0, 60.0])
    sample.shown_inputs = {'ImplicitFunction', 'SampleDimensions'}
    contour = example.add('vtk.vtkContourFilter', 3, 0)
    contour.shown_inputs = {'input', 'ContourValues'}
    plane = example.add('vtk.vtkPlane', 3, 140, Normal=[-1.0, 1.0, 0.0])
    plane.shown_inputs = {'Normal', 'Origin'}
    clip = example.add('vtk.vtkClipPolyData', 4, 60, previewed=True)
    clip.shown_inputs = {'input', 'ClipFunction', 'InsideOut'}
    example.wire(roundness, function, 'PhiRoundness')
    example.wire(function, sample, 'ImplicitFunction')
    example.wire(sample, contour, 'input')
    example.wire(contour, clip, 'input')
    example.wire(plane, clip, 'ClipFunction')
    return example.graph


def build_wave() -> Graph:
    """The points of a mesh go through NumPy and back into the mesh."""
    example = ExampleBuilder()
    sphere = example.add('vtk.vtkSphereSource', 0, 0, ThetaResolution=48, PhiResolution=96)
    sphere.shown_inputs = {'Radius'}
    mesh = example.add('vtk.vtkPolyData', 1, 0)
    mesh.shown_inputs = {'input'}
    heights = example.add('numpy.take', 2, 60, indices='2', axis=1)
    heights.shown_inputs = {'a', 'indices', 'axis'}
    frequency = example.add('inputs.number_slider', 2, 220, value=25.0, minimum=0.0, maximum=60.0)
    phases = example.add('numpy.multiply', 3, 150)
    waves = example.add('numpy.sin', 4, 150)
    shifts = example.add('numpy.outer', 5, 150, b='0.06, 0, 0')
    points = example.add('numpy.add', 6, 60)
    result = example.add('vtk.vtkPolyData', 7, 0, previewed=True)
    result.shown_inputs = {'input', 'Points'}
    example.wire(sphere, mesh, 'input')
    example.wire(mesh, heights, 'a', source_port='Points')
    example.wire(heights, phases, 'x1')
    example.wire(frequency, phases, 'x2')
    example.wire(phases, waves, 'x')
    example.wire(waves, shifts, 'a')
    example.wire(mesh, points, 'x1', source_port='Points')
    example.wire(shifts, points, 'x2')
    example.wire(mesh, result, 'input')
    example.wire(points, result, 'Points')
    return example.graph


def main() -> None:
    folder = get_resource_path(EXAMPLES_FOLDER)
    folder.mkdir(parents=True, exist_ok=True)
    for name, graph in (
        ('Twisted tower', build_twisted_tower()),
        ('Beads on a helix', build_beads_on_a_helix()),
        ('Implicit surface', build_implicit_surface()),
        ('Wave through NumPy', build_wave()),
    ):
        document = build_document(graph=graph, name=name)
        content = document.model_dump_json(indent=2, exclude_none=True)
        (folder / f'{name}.json').write_text(f'{content}\n', encoding='utf-8')


if __name__ == '__main__':
    main()
