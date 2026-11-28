
from typing import Dict
from typing import NewType

from pathlib import Path

from umlshapes.frames.DiagramFrame import FrameId
from umlshapes.frames.ClassDiagramFrame import ClassDiagramFrame
from umlshapes.frames.UseCaseDiagramFrame import UseCaseDiagramFrame
from umlshapes.frames.SequenceDiagramFrame import SequenceDiagramFrame

from umlshapes.links.UmlAggregation import UmlAggregation
from umlshapes.links.UmlAssociation import UmlAssociation
from umlshapes.links.UmlComposition import UmlComposition
from umlshapes.links.UmlInheritance import UmlInheritance
from umlshapes.links.UmlInterface import UmlInterface

from umlshapes.shapes.UmlActor import UmlActor
from umlshapes.shapes.UmlClass import UmlClass
from umlshapes.shapes.UmlNote import UmlNote
from umlshapes.shapes.UmlText import UmlText
from umlshapes.shapes.UmlUseCase import UmlUseCase

from umldiagrammer.pubsubengine.IAppPubSubEngine import UniqueId


FrameIdMap = NewType('FrameIdMap', Dict[FrameId, ClassDiagramFrame | UseCaseDiagramFrame | SequenceDiagramFrame])

APPLICATION_FRAME_ID: UniqueId = UniqueId('FEED ZOMBIES')
EDIT_MENU_HANDLER_ID: UniqueId = UniqueId('REALITY DENIAL')
NOTEBOOK_ID:          UniqueId = UniqueId('SURRENDER MONKEYS')
ACTION_SUPERVISOR_ID: UniqueId = UniqueId('CAT HERDER')

UmlShapeGenre = UmlActor | UmlNote | UmlText | UmlUseCase | UmlClass
UmlLinkGenre  = UmlInheritance | UmlInterface | UmlAssociation | UmlComposition | UmlAggregation

UmlAssociationGenre = UmlAssociation | UmlComposition | UmlAggregation

APP_MODE: str = 'APP_MODE'

HACK_ADJUST_EXIT_HEIGHT: int = 52    # TODO: I think this is the status bar and the title area

# Used to log error messages or general logging messages by using the standard
# Python logging mechanism
# Needs to match the name in loggingConfiguration.json
MAIN_LOGGING_NAME: str = "UmlDiagrammer"

DIAGRAMMER_IN_TEST_MODE: Path = Path('/tmp/UmlDiagrammer.txt')
