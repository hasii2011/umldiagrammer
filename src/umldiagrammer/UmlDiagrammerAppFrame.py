
from typing import List
from typing import Type
from typing import cast
from typing import NewType

from logging import Logger
from logging import getLogger

from pathlib import Path

from wx import BOTH
from wx import EXPAND
from wx import ID_FILE1
from wx import EVT_CLOSE
from wx import EVT_ACTIVATE
from wx import STB_DEFAULT_STYLE
from wx import EVT_WINDOW_DESTROY
from wx import DEFAULT_FRAME_STYLE
from wx import FileHistoryMenuPathStyle

from wx import Point
from wx import Size
from wx import Sizer
from wx import Menu
from wx import MenuBar
from wx import CommandEvent
from wx import CloseEvent
from wx import ActivateEvent
from wx import WindowDestroyEvent

from wx import CallAfter as wxCallAfter
from wx import Yield as wxYield

from wx.aui import AuiToolBar

from wx.lib.sized_controls import SizedFrame
from wx.lib.sized_controls import SizedPanel

from codeallybasic.Position import Position
from codeallybasic.Dimensions import Dimensions

from umlshapes.preferences.UmlPreferences import UmlPreferences

from umlshapes.frames.DiagramFrame import FrameId

from umlshapes.pubsubengine.UmlPubSubEngine import UmlPubSubEngine
from umlshapes.pubsubengine.UmlMessageType import UmlMessageType
from umlshapes.pubsubengine.IUmlPubSubEngine import IUmlPubSubEngine

from umlio.IOTypes import UmlProject
from umlio.IOTypes import XML_SUFFIX
from umlio.IOTypes import PROJECT_SUFFIX
from umlio.IOTypes import DEFAULT_PROJECT_PATH

from umlextensions.ExtensionsPubSub import ExtensionsPubSub

from umldiagrammer import START_STOP_MARKER
from umldiagrammer.DiagrammerTypes import DIAGRAMMER_IN_TEST_MODE

from umldiagrammer.ProjectHistory import ProjectHistory
from umldiagrammer.ProjectHistoryConfiguration import ProjectHistoryConfiguration

from umldiagrammer.DiagrammerTypes import FrameIdMap
from umldiagrammer.DiagrammerTypes import APPLICATION_FRAME_ID

from umldiagrammer.ActionMap import ActionMap
from umldiagrammer.UIAction import UIAction
from umldiagrammer.UIIdentifiers import UIIdentifiers
from umldiagrammer.IApplicationRestarter import IApplicationRestarter
from umldiagrammer.SequenceDiagramMenuHandler import SD_DROPDOWN_TOOL_IDS

from umldiagrammer.UIMenuCreator import UIMenuCreator
from umldiagrammer.UmlNotebook import UmlNotebook
from umldiagrammer.UmlProjectIO import UmlProjectIO
from umldiagrammer.UmlProjectPanel import UmlProjectPanel
from umldiagrammer.actionsupervisor.ActionSupervisor import ActionSupervisor

from umldiagrammer.data.ProjectDossier import ProjectDossier

from umldiagrammer.preferences.DiagrammerPreferences import DiagrammerPreferences
from umldiagrammer.menuHandlers.DiagrammerFileDropTarget import DiagrammerFileDropTarget
from umldiagrammer.preferences.ProjectHistoryDisplayType import ProjectHistoryDisplayType

from umldiagrammer.pubsubengine.MessageType import MessageType
from umldiagrammer.pubsubengine.AppPubSubEngine import AppPubSubEngine
from umldiagrammer.pubsubengine.IAppPubSubEngine import IAppPubSubEngine

from umldiagrammer.toolbar.ToolBarCreator import ToolBarCreator
from umldiagrammer.toolbar.ToolBarPosition import ToolBarPosition

PROJECT_WILDCARD: str = f'UML Diagrammer files (*.{PROJECT_SUFFIX})|*{PROJECT_SUFFIX}'
XML_WILDCARD:     str = f'Extensible Markup Language (*.{XML_SUFFIX})|*{XML_SUFFIX}'

ID_REFERENCE = NewType('ID_REFERENCE', int)

PROJECT_HISTORY_BASE_FILENAME: str = 'umlDiagrammerRecentProjects.ini'
VENDOR_NAME:                   str = 'ElGatoMalo'
APPLICATION_NAME:              str = 'UmlDiagrammer'


class UmlDiagrammerAppFrame(SizedFrame):
    """
    Provides two methods for the main diagram class.  Either open the last opened project
    or open an empty project
    """
    def __init__(self, applicationRestarter: Type[IApplicationRestarter]):
        self.logger: Logger = getLogger(__name__)

        self._applicationRestarter:        Type[IApplicationRestarter] = applicationRestarter
        self._preferences:                 DiagrammerPreferences       = DiagrammerPreferences()
        self._umlPreferences:              UmlPreferences              = UmlPreferences()
        self._helpTextShown:               bool                        = False
        self._overrideProgramExitSize:     bool                        = False
        self._overrideProgramExitPosition: bool                        = False
        self._tipsAlreadyDisplayed:        bool                        = False
        self._umlNotebook:                 UmlNotebook                 = cast(UmlNotebook, None)

        if self._preferences.fullScreen is True:
            super().__init__(parent=None, title='UML Diagrammer')
            self.Maximize(True)
            self.CentreOnScreen()
        else:
            appSize:    Size = Size(self._preferences.startupSize.width, self._preferences.startupSize.height)
            frameStyle: int  = self._getFrameStyle()
            super().__init__(parent=None, title='UML Diagrammer', size=appSize, style=frameStyle)

        self._configureContentsPane()

        self._appPubSubEngine:  IAppPubSubEngine = AppPubSubEngine()
        self._umlPubSubEngine:  IUmlPubSubEngine = UmlPubSubEngine()
        self._actionSupervisor: ActionSupervisor = ActionSupervisor(
            appPubSubEngine=self._appPubSubEngine,
            umlPubSubEngine=self._umlPubSubEngine
        )

        self._uiMenuCreator:    UIMenuCreator    = self._createApplicationMenuBar()
        self._editMenu:         Menu             = self._uiMenuCreator.editMenu
        self._extensionsPubSub: ExtensionsPubSub = self._uiMenuCreator.extensionsMenuHandler.extensionsPubSub
        self._projectHistory:   ProjectHistory   = self._setupProjectHistory(uiMenuCreator=self._uiMenuCreator)

        self._initializeFrameEventsAndDropTarget()

        self._toolBarCreator: ToolBarCreator = self._createToolBar(uiMenuCreator=self._uiMenuCreator)
        self._tb:             AuiToolBar     = self._toolBarCreator.toolBar

        self._subscribeToMessagesWeHandle()
        self._setApplicationPosition()
        self.Show(True)
        self._setTestItems()

    def _onClose(self, _event: CloseEvent):
        """
        Handle application frame close event.
        """
        self.Close()

    def Close(self, force: bool = False) -> bool:
        """
        Closing handler overload. Save files and ask for confirmation.
        """
        # Close all files
        if self._umlNotebook is not None:
            self._umlNotebook.handleUnsavedProjects()
        if self._overrideProgramExitPosition is False:
            # Only save position we are not in full screen
            if self._preferences.centerAppOnStartup is False:
                currentPoint: Point = self.GetPosition()
                pos: Position = Position(x=currentPoint.x, y=currentPoint.y)
                self._preferences.startupPosition = pos
                self.logger.info(f'Set new startup position: {pos}')

        # Show full screen ?
        if self._preferences.fullScreen is False:

            if self._overrideProgramExitSize is False:
                ourSize: Size = self.GetSize()

                # See issue https://github.com/hasii2011/umldiagrammer/issues/3q1
                # I need to check this on a larger monitor;
                # This does not seem to be needed anymore since I change the frame style
                # self._preferences.startupSize = Dimensions(width=ourSize.GetWidth(), height=ourSize.GetHeight() - HACK_ADJUST_EXIT_HEIGHT)
                self._preferences.startupSize = Dimensions(width=ourSize.GetWidth(), height=ourSize.GetHeight())
                self.logger.info(f'Set new startup size: {ourSize}')

        self.logger.info(f'UML Diagrammer execution complete')
        self.logger.info(START_STOP_MARKER)
        self.Destroy()

        #
        # Cleanup in case we were running in test mode
        #
        DIAGRAMMER_IN_TEST_MODE.unlink(missing_ok=True)

        return True

    def DoGiveHelp(self, text: str, show: bool):
        """
        Overrides wx.Frame.DoGiveHelp so AuiToolBar items without long-help
        strings do not clear or overwrite active status bar prompts on mouse
        motion or leave events, while preserving menu bar help text restoration.

        Args:
            text: Help text to display in the status bar
            show: True when showing help text, False when clearing/restoring
        """
        if show is True:
            if text != '':
                self._helpTextShown = True
                super().DoGiveHelp(text, True)
            elif self._helpTextShown is True:
                self._helpTextShown = False
                super().DoGiveHelp('', False)
        else:
            if self._helpTextShown is True:
                self._helpTextShown = False
                super().DoGiveHelp('', False)

    def _onWindowDestroy(self, _event: WindowDestroyEvent):
        """
        TODO: Maybe this belongs in the Close handler
        A little extra cleanup is required for the FileHistory control;
        Take time to persist the file history
        Args:
            _event:
        """
        #
        # On OS X this gets stored in ~/Library/Preferences
        # Nothing I did to the FileHistoryConfiguration object seemed to change that
        projectHistoryConfiguration: ProjectHistoryConfiguration = ProjectHistoryConfiguration(appName=APPLICATION_NAME,
                                                                                               vendorName=VENDOR_NAME,
                                                                                               localFilename=PROJECT_HISTORY_BASE_FILENAME)

        self._projectHistory.Save(projectHistoryConfiguration)

    def loadProjectByFilename(self, fileName: str):
        """
        Used by the App when MAC OS passes file names

        Args:
            fileName:
        """
        self._loadProjectByName(fileName=fileName)

    def loadLastOpenedProject(self):

        lastOpenFileName: str = self._projectHistory.GetHistoryFile(0)
        self._loadProjectByName(fileName=lastOpenFileName)

    def loadEmptyProject(self):
        umlProject: UmlProject = UmlProject.emptyProject()
        self._displayProject(umlProject=umlProject)

    def _loadProjectByName(self, fileName: str):
        """
        DRY
        Args:
            fileName:   File name to open
        """
        umlProjectIO: UmlProjectIO = UmlProjectIO(appPubSubEngine=self._appPubSubEngine)
        umlProject:   UmlProject   = umlProjectIO.readProject(fileToOpen=fileName)

        self._displayProject(umlProject=umlProject)

    def _onNewAction(self, event: CommandEvent):
        """
        The tool bar and associated menu selections activate this method;  The
        action map is a map of wxPython events to UI actions.  Most of the
        time actions are a 2 step process.  For example, placing a class symbol
        on the diagrammer frame.  The user selects the action.  The UI waits for
        the placement coordinate.  Then it does the placement.
        Actions are cleared if the user selects the pointer tools.  AKA, the arrow

        Args:
            event:
        """
        eventId:       int      = event.GetId()
        currentAction: UIAction = ActionMap[eventId]

        self.logger.debug(f'Do an action {currentAction}')
        self._doToolSelect(toolId=eventId)
        self._actionSupervisor.currentAction = currentAction
        self._toolBarCreator.updateSDToolTooltip(action=self._actionSupervisor.activeSDAction)
        wxYield()

    def _onActivate(self, event: ActivateEvent):
        """
        EVT_ACTIVATE Callback; display tips frame.
        But only on the first activation
        TODO: This belongs somewhere else

        Args:
            event:
        """
        self.logger.debug(f'_onActivate event: {event.GetActive()=}')
        if self._tipsAlreadyDisplayed is True:
            pass
        else:
            self.logger.debug(f'Displaying Tips is not yet implemented.  And may never be!!')
            self._tipsAlreadyDisplayed = True
        event.Skip()    # Allow native wx activation processing to continue cleanly!

    def _selectToolListener(self, toolId: int):
        """
        First clean them all, then select the required one

        Args:
            toolId:  The ID of the icon to toggle
        """
        self._doToolSelect(toolId=toolId)
        self._toolBarCreator.updateSDToolTooltip(action=self._actionSupervisor.activeSDAction)

    def _openProjectListener(self, umlProject: UmlProject):
        self._displayProject(umlProject=umlProject)
        #
        # Blindly re-enable if we open more than 1 project
        #
        self._toolBarCreator.enableToolBar()
        self._uiMenuCreator.enableMenus()

    def _saveProjectListener(self):
        """
        Saves the current project
        """
        projectDossier: ProjectDossier = self._umlNotebook.currentProject
        umlProject:     UmlProject     = projectDossier.umlProject

        umlProjectIO:   UmlProjectIO   = UmlProjectIO(appPubSubEngine=self._appPubSubEngine)

        if umlProject.fileName == DEFAULT_PROJECT_PATH:
            savedPath: str = umlProjectIO.saveAsProject(umlProject=projectDossier.umlProject)
            if savedPath != '' and Path(savedPath) != DEFAULT_PROJECT_PATH:
                self._projectHistory.AddFileToHistory(filename=savedPath)
        else:
            if projectDossier.modified is True:
                umlProjectIO.saveProject(umlProject=umlProject)
            else:
                self.SetStatusText(text='No save needed, project not modified')

    def _saveNamedProjectListener(self, umlProject: UmlProject):

        umlProjectIO:   UmlProjectIO   = UmlProjectIO(appPubSubEngine=self._appPubSubEngine)

        if umlProject.fileName == DEFAULT_PROJECT_PATH:
            projectName: str = umlProjectIO.saveAsProject(umlProject=umlProject)
        else:
            umlProjectIO.saveProject(umlProject=umlProject)
            projectName = str(umlProject.fileName)

        if projectName != '' and Path(projectName) != DEFAULT_PROJECT_PATH:
            self._projectHistory.AddFileToHistory(projectName)

    def _saveAsProjectListener(self):
        """
        Save As the current project
        """
        projectDossier: ProjectDossier = self._umlNotebook.currentProject

        assert projectDossier.umlProject is not None, 'This is a developer error'

        umlProjectIO: UmlProjectIO = UmlProjectIO(appPubSubEngine=self._appPubSubEngine)
        savedPath:    str          = umlProjectIO.saveAsProject(umlProject=projectDossier.umlProject)
        if savedPath != '' and Path(savedPath) != DEFAULT_PROJECT_PATH:
            self._projectHistory.AddFileToHistory(filename=savedPath)

    def _updateApplicationStatusListener(self, message: str):

        resolvedMessage: str = self._actionSupervisor.resolveStatusMessage(message=message)
        self.logger.debug(f'{resolvedMessage=}')
        self.SetStatusText(resolvedMessage)

    def _overrideProgramExitPositionListener(self):
        self._overrideProgramExitPosition = True

    def _noOpenProjectsListener(self):
        self._toolBarCreator.disableToolBar()
        self._uiMenuCreator.disableMenus()

    def _registerNewFrameListener(self, frameId: FrameId):
        self._doRegistration(frameId=frameId)

    def _restartApplicationListener(self):
        wxCallAfter(self._performRestart)

    def _performRestart(self):
        """
        Cleanly closes the application frame, saving open projects and geometry,
        and delegates process restart to the application restarter.
        """
        self.logger.info('Restarting UML Diagrammer application...')
        self.Close()
        self._applicationRestarter.restart()

    def _doToolSelect(self, toolId: int):

        toolBar:    AuiToolBar = self._toolBarCreator.toolBar
        toolBarIds: List[int]  = self._toolBarCreator.toolBarIds

        effectiveToolId: int = toolId
        if toolId in SD_DROPDOWN_TOOL_IDS:
            effectiveToolId = UIIdentifiers.ID_SD_MESSAGE

        for deselectedToolId in toolBarIds:
            toolBar.ToggleTool(deselectedToolId, False)
        toolBar.SetToolSticky(UIIdentifiers.ID_SD_MESSAGE, False)

        if effectiveToolId == UIIdentifiers.ID_SD_MESSAGE:
            toolBar.SetToolSticky(UIIdentifiers.ID_SD_MESSAGE, True)
        else:
            toolBar.ToggleTool(effectiveToolId, True)

        toolBar.Refresh(False)

    def _displayProject(self, umlProject: UmlProject):
        """
        This methods takes the UML project and displays it in the UI.  As a
        side affect (bad) adds the file name to the fileHistory

        Args:
            umlProject:  The project to display in the UI

        """
        self.logger.info(f'Displaying: {umlProject.fileName}')

        #
        # On start up we load an empty project and thier will be no notebook
        # Lazy UI creation
        # noinspection PyUnreachableCode
        if self._umlNotebook is None:
            sizedPanel: SizedPanel = self.GetContentsPane()
            self._umlNotebook = UmlNotebook(sizedPanel,
                                            appPubSubEngine=self._appPubSubEngine,
                                            umlPubSubEngine=self._umlPubSubEngine,
                                            extensionsPubSub=self._extensionsPubSub
                                            )
            self._manuallyDockToolBar(sizedPanel=sizedPanel)

        # Add the new project FIRST
        projectPanel: UmlProjectPanel = UmlProjectPanel(self._umlNotebook,
                                                        appPubSubEngine=self._appPubSubEngine,
                                                        umlPubSubEngine=self._umlPubSubEngine,
                                                        umlProject=umlProject,
                                                        editMenu=self._editMenu
                                                        )

        self._umlNotebook.addProject(projectPanel=projectPanel)
        #
        # The notebook has 'n' pages before this call
        # Close the default project SECOND, but ONLY if we aren't currently loading it!
        if umlProject.fileName != DEFAULT_PROJECT_PATH:
            self._umlNotebook.closeDefaultProject()

        frameIdMap: FrameIdMap = projectPanel.frameIdMap

        for frameId in frameIdMap.keys():
            self._doRegistration(frameId)

        if umlProject.fileName != DEFAULT_PROJECT_PATH:
            self._projectHistory.AddFileToHistory(filename=str(umlProject.fileName))

    def _doRegistration(self, frameId):
        """
        Get notified when s frame asks us to update the application status
        The action supervisor handles other relevant messages.  See that method

        Args:
            frameId:
        """

        self._umlPubSubEngine.subscribe(UmlMessageType.UPDATE_APPLICATION_STATUS,
                                        frameId=frameId,
                                        listener=self._updateApplicationStatusListener)

        self._actionSupervisor.registerNewFrame(frameId=frameId)

    def _manuallyDockToolBar(self, sizedPanel: SizedPanel):
        """
        Manually docks the toolbar within the contents sizer for trailing positions.

        SizedPanel automatically manages child controls in its sizer according
        to their instantiation order. Because the toolbar is instantiated during
        frame initialization before the notebook exists, it defaults to index 0
        (top or left). For BOTTOM and RIGHT placements, this method detaches the
        toolbar and appends it after the notebook so it docks at the trailing edge.
        """
        if self._preferences.toolBarPosition in [ToolBarPosition.BOTTOM, ToolBarPosition.RIGHT]:
            contentsSizer: Sizer = sizedPanel.GetSizer()
            contentsSizer.Detach(self._tb)
            contentsSizer.Add(self._tb, 0, EXPAND)
            sizedPanel.Layout()

    def _getFrameStyle(self) -> int:
        """
        wxPython 4.2.4 update:  using FRAME_TOOL_WINDOW causes the title to be above the toolbar
        in production mode use FRAME_TOOL_WINDOW

        Note:  Getting the environment variable from the plist dictionary (LSEnvironment) only works
        by double-clicking on the built application;  We simulate that with a PyCharm custom Run/Debug
        configuration

        Returns:  An appropriate frame style
        """
        frameStyle: int = DEFAULT_FRAME_STYLE
        return frameStyle

    def _configureContentsPane(self):
        sizedPanel: SizedPanel = self.GetContentsPane()
        sizedPanel.SetSizerProps(expand=True, proportion=1)

        toolBarPosition: ToolBarPosition = self._preferences.toolBarPosition
        if toolBarPosition in [ToolBarPosition.LEFT, ToolBarPosition.RIGHT]:
            sizedPanel.SetSizerType('horizontal')
        else:
            sizedPanel.SetSizerType('vertical')

    def _createApplicationMenuBar(self) -> UIMenuCreator:

        uiMenuCreator: UIMenuCreator = UIMenuCreator(frame=self, appPubSubEngine=self._appPubSubEngine, umlPubSubEngine=self._umlPubSubEngine)

        menuBar:        MenuBar = MenuBar()
        fileMenu:       Menu    = uiMenuCreator.fileMenu
        editMenu:       Menu    = uiMenuCreator.editMenu
        extensionsMenu: Menu    = uiMenuCreator.extensionsMenu
        helpMenu:       Menu    = uiMenuCreator.helpMenu

        menuBar.Append(fileMenu,       'File')
        menuBar.Append(editMenu,       'Edit')
        menuBar.Append(extensionsMenu, 'Extensions')
        menuBar.Append(helpMenu,       'Help')

        self.SetMenuBar(menuBar)
        uiMenuCreator.helpMenuHandler.setupPubSubTracing()

        return uiMenuCreator

    def _setupProjectHistory(self, uiMenuCreator: UIMenuCreator) -> ProjectHistory:
        """
        The file is at ~/Library/Preferences/umlDiagrammerRecentProjects.ini
        Args:
            uiMenuCreator: Menu creator providing fileMenu and fileMenuHandler

        Returns:  A FileHistory object
        """
        projectHistory: ProjectHistory           = ProjectHistory(idBase=ID_FILE1)
        fhStyle:        FileHistoryMenuPathStyle = ProjectHistoryDisplayType.toWxMenuPathStyle(self._preferences.fileHistoryDisplay)
        projectHistory.SetMenuPathStyle(style=fhStyle)

        fileHistoryConfiguration: ProjectHistoryConfiguration = ProjectHistoryConfiguration(
            appName=APPLICATION_NAME,
            vendorName=VENDOR_NAME,
            localFilename=PROJECT_HISTORY_BASE_FILENAME
        )

        projectHistory.UseMenu(uiMenuCreator.fileMenu)
        projectHistory.Load(fileHistoryConfiguration)
        uiMenuCreator.fileMenuHandler.fileHistory = projectHistory

        self.logger.debug(f'{fileHistoryConfiguration.GetPath()=}')

        return projectHistory

    def _initializeFrameEventsAndDropTarget(self):
        self.CreateStatusBar(style=STB_DEFAULT_STYLE)
        self.SetAutoLayout(True)
        self.SetDropTarget(DiagrammerFileDropTarget(appPubSubEngine=self._appPubSubEngine))

        self.Bind(EVT_ACTIVATE,       self._onActivate)
        self.Bind(EVT_CLOSE,          self._onClose)
        self.Bind(EVT_WINDOW_DESTROY, self._onWindowDestroy)

    def _createToolBar(self, uiMenuCreator: UIMenuCreator) -> ToolBarCreator:

        toolBarCreator: ToolBarCreator = ToolBarCreator(
            self,
            fileMenuHandler=uiMenuCreator.fileMenuHandler,
            editMenuHandler=uiMenuCreator.editMenuHandler,
            newActionCallback=self._onNewAction,
            actionSupervisor=self._actionSupervisor
        )
        toolBarCreator.toolBar.Realize()
        self.logger.debug(f'{toolBarCreator.toolBar.GetToolBitmapSize()=}')
        return toolBarCreator

    def _subscribeToMessagesWeHandle(self):

        self._appPubSubEngine.subscribe(messageType=MessageType.OPEN_PROJECT,    uniqueId=APPLICATION_FRAME_ID, listener=self._openProjectListener)
        self._appPubSubEngine.subscribe(messageType=MessageType.SAVE_PROJECT,    uniqueId=APPLICATION_FRAME_ID, listener=self._saveProjectListener)
        self._appPubSubEngine.subscribe(messageType=MessageType.SAVE_AS_PROJECT, uniqueId=APPLICATION_FRAME_ID, listener=self._saveAsProjectListener)
        self._appPubSubEngine.subscribe(messageType=MessageType.SELECT_TOOL,     uniqueId=APPLICATION_FRAME_ID, listener=self._selectToolListener)

        self._appPubSubEngine.subscribe(messageType=MessageType.UPDATE_APPLICATION_STATUS_MSG,  uniqueId=APPLICATION_FRAME_ID, listener=self._updateApplicationStatusListener)
        self._appPubSubEngine.subscribe(messageType=MessageType.OVERRIDE_PROGRAM_EXIT_POSITION, uniqueId=APPLICATION_FRAME_ID, listener=self._overrideProgramExitPositionListener)

        self._appPubSubEngine.subscribe(messageType=MessageType.REGISTER_NEW_FRAME,           uniqueId=APPLICATION_FRAME_ID, listener=self._registerNewFrameListener)
        self._appPubSubEngine.subscribe(messageType=MessageType.SAVE_NAMED_PROJECT,           uniqueId=APPLICATION_FRAME_ID, listener=self._saveNamedProjectListener)
        self._appPubSubEngine.subscribe(messageType=MessageType.NO_OPEN_PROJECTS,             uniqueId=APPLICATION_FRAME_ID, listener=self._noOpenProjectsListener)
        self._appPubSubEngine.subscribe(messageType=MessageType.RESTART_APPLICATION_REQUEST,  uniqueId=APPLICATION_FRAME_ID, listener=self._restartApplicationListener)

    def _setApplicationPosition(self):
        """
        Position the application frame according to user preferences.
        """
        if self._preferences.fullScreen is False:
            if self._preferences.centerAppOnStartup is True:
                self.Center(BOTH)  # Center on the screen
            else:
                appPosition: Position = self._preferences.startupPosition
                self.SetPosition(pt=Point(x=appPosition.x, y=appPosition.y))

    def _setTestItems(self):
        """
        If we are in test mode:

        * Override user application positioning
        * Create the running indicator file
        * Create the running indicator file

        """
        if self._preferences.inTestMode is True:
            testPosition: Position   = self._preferences.testPosition
            testSize:     Dimensions = self._preferences.testSize

            self.SetPosition(pt=Point(x=testPosition.x, y=testPosition.y))
            self.SetSize(width=testSize.width, height=testSize.height)

            iAmRunningPath: Path = Path(DIAGRAMMER_IN_TEST_MODE)
            iAmRunningPath.touch()
