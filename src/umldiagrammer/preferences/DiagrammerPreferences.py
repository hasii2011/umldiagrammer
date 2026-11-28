from pathlib import Path

from codeallybasic.Position import Position
from codeallybasic.Dimensions import Dimensions
from codeallybasic.SingletonV3 import SingletonV3
from codeallybasic.SecureConversions import SecureConversions

from codeallybasic.DynamicConfiguration import SectionName
from codeallybasic.DynamicConfiguration import Sections
from codeallybasic.DynamicConfiguration import KeyName
from codeallybasic.DynamicConfiguration import ValueDescription
from codeallybasic.DynamicConfiguration import ValueDescriptions
from codeallybasic.DynamicConfiguration import DynamicConfiguration

from umldiagrammer.preferences.ProjectHistoryDisplayType import ProjectHistoryDisplayType
from umldiagrammer.preferences.ProjectTabPosition import ProjectTabPosition

from umldiagrammer.toolbar.ToolBarIconSize import ToolBarIconSize
from umldiagrammer.toolbar.ToolBarPosition import ToolBarPosition
from umldiagrammer.toolbar.ToolBarTheme import ToolBarTheme

DEFAULT_TB_ICON_SIZE:     str = ToolBarIconSize.LARGE.value
DEFAULT_STARTUP_SIZE:     str = Dimensions(1024, 768).__str__()
DEFAULT_STARTUP_POSITION: str = Position(5, 5).__str__()

TEST_POSITION: str = Position(20, 40).__str__()
TEST_SIZE:     str = str(Dimensions(1247, 842))

DEFAULT_FILE_HISTORY_DISPLAY: str = ProjectHistoryDisplayType.SHOW_NEVER.value
DEFAULT_TOOLBAR_POSITION:     str = ToolBarPosition.RIGHT.value
DEFAULT_TOOLBAR_THEME:        str = ToolBarTheme.MINIMALIST_GLPYH.value

DEFAULT_PROJECT_TAB_POSITION: str = ProjectTabPosition.TOP.value

DEFAULT_OPEN_FILE_PATH:     Path = Path('/Users/humberto.a.sanchez.ii/UmlDiagramProjects/OpenFileEventTest.udt')
DEFAULT_DIAGRAMS_DIRECTORY: Path = Path('/tmp')

SECTION_GENERAL: ValueDescriptions = ValueDescriptions(
    {
        KeyName('loadLastOpenedProject'):   ValueDescription(defaultValue='False',  deserializer=SecureConversions.secureBoolean),
        KeyName('autoResizeShapesOnEdit'):  ValueDescription(defaultValue='True',   deserializer=SecureConversions.secureBoolean),
        KeyName('diagramsDirectory'):       ValueDescription(defaultValue=str(DEFAULT_DIAGRAMS_DIRECTORY), deserializer=Path),

        KeyName('toolBarIconSize'):         ValueDescription(defaultValue=DEFAULT_TB_ICON_SIZE,    deserializer=ToolBarIconSize.deSerialize, enumUseValue=True),
        KeyName('toolbarTheme'):            ValueDescription(defaultValue=DEFAULT_TOOLBAR_THEME,   deserializer=ToolBarTheme,                enumUseValue=True),
        KeyName('fileHistoryDisplay'): ValueDescription(defaultValue=DEFAULT_FILE_HISTORY_DISPLAY, deserializer=ProjectHistoryDisplayType,   enumUseValue=True),

        KeyName('saveOnlyWritesCompressed'): ValueDescription(defaultValue='True', deserializer=SecureConversions.secureBoolean),

        KeyName('displayProjectExtension'): ValueDescription(defaultValue='False', deserializer=SecureConversions.secureBoolean),
        KeyName('stickySDCreation'):        ValueDescription(defaultValue='True',  deserializer=SecureConversions.secureBoolean),

    }
)

SECTION_STARTUP: ValueDescriptions = ValueDescriptions (
    {
        KeyName('fullScreen'):         ValueDescription(defaultValue='False',                      deserializer=SecureConversions.secureBoolean),
        KeyName('startupSize'):        ValueDescription(defaultValue=DEFAULT_STARTUP_SIZE,         deserializer=Dimensions.deSerialize),
        KeyName('centerAppOnStartup'): ValueDescription(defaultValue='False',                      deserializer=SecureConversions.secureBoolean),
        KeyName('startupPosition'):    ValueDescription(defaultValue=DEFAULT_STARTUP_POSITION,     deserializer=Position.deSerialize),
        KeyName('toolBarPosition'):    ValueDescription(defaultValue=DEFAULT_TOOLBAR_POSITION,     deserializer=ToolBarPosition, enumUseValue=True),
        KeyName('projectTabPosition'): ValueDescription(defaultValue=DEFAULT_PROJECT_TAB_POSITION, deserializer=ProjectTabPosition, enumUseValue=True)
    }
)
SECTION_DEBUG: ValueDescriptions = ValueDescriptions(
    {
        KeyName('inTestMode'):     ValueDescription(defaultValue='False',                deserializer=SecureConversions.secureBoolean),
        KeyName('testPosition'):   ValueDescription(defaultValue=TEST_POSITION,          deserializer=Position.deSerialize),
        KeyName('testSize'):       ValueDescription(defaultValue=TEST_SIZE,              deserializer=Dimensions.deSerialize),
        KeyName('debugOpenFiles'): ValueDescription(defaultValue='False',                deserializer=SecureConversions.secureBoolean),
        KeyName('debugOpenFilePath'):   ValueDescription(defaultValue=str(DEFAULT_OPEN_FILE_PATH), deserializer=Path),

    }
)
DIAGRAMMER_SECTIONS: Sections = Sections(
    {
        SectionName('General'): SECTION_GENERAL,
        SectionName('Startup'): SECTION_STARTUP,
        SectionName('Debug'):   SECTION_DEBUG,
    }
)

class DiagrammerPreferences(DynamicConfiguration, metaclass=SingletonV3):
    def __init__(self):

        super().__init__(baseFileName='umlDiagrammer.ini', moduleName='umlDiagrammer', sections=DIAGRAMMER_SECTIONS)

        self._overrideProgramExitSize:     bool = False
        self._overrideProgramExitPosition: bool = False

        self._configParser.optionxform = str  # type: ignore
