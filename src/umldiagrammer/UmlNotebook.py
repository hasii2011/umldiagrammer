
from typing import List
from typing import NewType
from typing import Optional
from typing import cast
from typing import Callable

from logging import Logger
from logging import getLogger

from pathlib import Path

from wx import ID_YES
from wx import YES_NO
from wx import ICON_QUESTION
from wx import EVT_NOTEBOOK_PAGE_CHANGED

from wx import Notebook
from wx import BookCtrlEvent
from wx import MessageDialog
from wx import Size

from wx import CallLater

from wx.lib.sized_controls import SizedPanel

from umlextensions.ExtensionsTypes import ObjectBoundaryCallback
from umlextensions.ExtensionsTypes import ShapeBoundaries

from umlshapes.frames.UmlFrame import Ltrb
from umlshapes.frames.DiagramFrame import FrameId
from umlshapes.frames.UmlFrame import UmlFrame

from umlshapes.pubsubengine.IUmlPubSubEngine import IUmlPubSubEngine
from umlshapes.pubsubengine.UmlMessageType import UmlMessageType

from umlextensions.ExtensionsTypes import LinkInformation
from umlextensions.ExtensionsTypes import CreatedLinkCallback

from umlshapes.commands.CreateLinkCommand import CreateLinkCommand
from umlshapes.commands.DeleteLinkCommand import DeleteLinkCommand

from umlshapes.types.UmlPosition import UmlPosition
from umlshapes.types.UmlPosition import UmlPositions


from umlio.IOTypes import UmlDocumentType
from umlio.IOTypes import DEFAULT_PROJECT_PATH

from umlextensions.ExtensionsPubSub import ExtensionsMessageType
from umlextensions.ExtensionsPubSub import ExtensionsPubSub
from umlextensions.ExtensionsTypes import FrameInformation
from umlextensions.ExtensionsTypes import FrameSize

from umldiagrammer.DiagrammerTypes import APPLICATION_FRAME_ID
from umldiagrammer.DiagrammerTypes import NOTEBOOK_ID
from umldiagrammer.DiagrammerTypes import EDIT_MENU_HANDLER_ID
from umldiagrammer.DiagrammerTypes import ACTION_SUPERVISOR_ID
from umldiagrammer.DiagrammerTypes import UmlLinkGenre
from umldiagrammer.DiagrammerTypes import UmlShapeGenre

from umldiagrammer.UmlProjectIO import UmlProjectIO

from umldiagrammer.UmlProjectPanel import UmlProjectPanel
from umldiagrammer.data.ProjectDossier import ProjectDossier
from umldiagrammer.preferences.DiagrammerPreferences import DiagrammerPreferences
from umldiagrammer.preferences.ProjectTabPosition import ProjectTabPosition

from umldiagrammer.pubsubengine.IAppPubSubEngine import IAppPubSubEngine
from umldiagrammer.pubsubengine.MessageType import MessageType


PathList = NewType('PathList', List[Path])

OpenProjectsCallback = Callable[[PathList], None]

MODIFIED_INDICATOR: str = '*'

class UmlNotebook(Notebook):
    """
    Our own version of a notebook.  Essentially, we need to keep track when the notebook page selection
    changes.  This includes when we add new project tabs

    Project Names are just the project file name with the suffix (aka, just the stem)

    """
    def __init__(self, sizedPanel: SizedPanel, appPubSubEngine: IAppPubSubEngine, umlPubSubEngine: IUmlPubSubEngine, extensionsPubSub: ExtensionsPubSub):
        """
        Manages Project Panels

        Args:
            sizedPanel:
            appPubSubEngine:
            umlPubSubEngine:
            extensionsPubSub:
        """

        self.logger:            Logger           = getLogger(__name__)
        self._appPubSubEngine:  IAppPubSubEngine = appPubSubEngine
        self._umlPubSubEngine:  IUmlPubSubEngine = umlPubSubEngine
        self._extensionsPubSub: ExtensionsPubSub = extensionsPubSub

        self._preferences:      DiagrammerPreferences = DiagrammerPreferences()

        style: int = ProjectTabPosition.toWxNotebookPosition(self._preferences.projectTabPosition)
        super().__init__(sizedPanel, style=style)

        # noinspection PyUnresolvedReferences
        self.SetSizerProps(expand=True, proportion=1)

        self.Bind(EVT_NOTEBOOK_PAGE_CHANGED, self._onNewProjectDisplayed)

        CallLater(millis=100, callableObj=self.PostSizeEventToParent)
        self._subscribeToApplicationMessages()
        self._subscribeToExtensionsMessages()

    @property
    def currentProject(self) -> ProjectDossier:
        from umlio.IOTypes import UmlProject

        projectPanel: Optional[UmlProjectPanel] = cast(UmlProjectPanel, self.GetCurrentPage())

        if projectPanel is None:
            return ProjectDossier(umlProject=cast(UmlProject, None), modified=False)
        else:
            return ProjectDossier(
                umlProject=projectPanel.umlProject,
                modified=projectPanel.umlProjectModified
            )

    def closeDefaultProject(self) -> bool:
        """
        Will close it if it is open

        Returns:  `True` if it was closed, else `False`
        """
        answer: bool = False

        projectCount: int = self.GetPageCount()

        for idx in range(projectCount):
            projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetPage(idx))
            if projectPanel.umlProject.fileName == DEFAULT_PROJECT_PATH:
                answer = True
                self._closeProject(projectPanel=projectPanel)
                break

        return answer

    def addProject(self, projectPanel: UmlProjectPanel):
        """
        Use this method to add a notebook page;  Do not use .AddPage directly
        Do not need to send the ACTIVE_DOCUMENT_CHANGED message since the UI
        fires a BookCtrlEvent, which we handle and fire the message there
        Args:
            projectPanel:
        """
        for frameId in projectPanel.frameIdMap.keys():
            self._umlPubSubEngine.subscribe(messageType=UmlMessageType.FRAME_MODIFIED, frameId=frameId, listener=self._frameModifiedListener)

        self.AddPage(page=projectPanel, text=projectPanel.umlProject.fileName.stem, select=True)

        self.logger.debug(f'{projectPanel.currentUmlFrameId=}')

    def handleUnsavedProjects(self):

        projectCount: int = self.GetPageCount()
        for idx in range(projectCount):
            projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetPage(idx))
            if projectPanel.umlProjectModified is True:
                self._closeProject(projectPanel=projectPanel)

    def _onNewProjectDisplayed(self, _event: BookCtrlEvent):
        """
        This fires when we add new projects.  Thus, we wind up sending the ACTIVE_DOCUMENT_CHANGED

        Args:
            _event:
        """
        projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetCurrentPage())
        frameId:      FrameId         = projectPanel.currentUmlFrameId

        self.logger.debug(f'{frameId=}')

        self._appPubSubEngine.sendMessage(messageType=MessageType.ACTIVE_DOCUMENT_CHANGED,
                                          uniqueId=EDIT_MENU_HANDLER_ID,
                                          activeFrameId=frameId
                                          )
        self._appPubSubEngine.sendMessage(messageType=MessageType.ACTIVE_DOCUMENT_CHANGED,
                                          uniqueId=ACTION_SUPERVISOR_ID,
                                          activeFrame=projectPanel.currentFrame
                                          )

    def _frameModifiedListener(self, modifiedFrameId: FrameId):     # noqa
        """
        Will only be issued when developer modifies current project

        I am assuming only the current frame can be modified.

        Args:
            modifiedFrameId:
        """
        self._indicateCurrentProjectModified()

    def _currentProjectSavedListener(self, projectPath: Path):
        """
        Will only be issued when the developer is on the current project

        Args:
            projectPath:

        """
        idx:              int = self.GetSelection()
        projectTitle:     str = self._currentProjectTitle
        modifiedTitleStr: str = projectTitle.strip(MODIFIED_INDICATOR)

        assert projectPath.stem == modifiedTitleStr, 'I guess my assumption was wrong'

        self.logger.debug(f'{modifiedTitleStr}')
        self.SetPageText(idx, modifiedTitleStr)

        projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetCurrentPage())
        projectPanel.umlProjectModified = False

    def _projectRenamedListener(self, oldName: str, newName: str):
        """
        Will only be issued when developer modifies current project

        Args:
            oldName:  Old project name (bare file name)
            newName:  New project name (bare file name)
        """
        idx:          int = self.GetSelection()
        projectTitle: str = self.GetPageText(idx).strip(MODIFIED_INDICATOR)  # just in case
        assert projectTitle == oldName, 'I guess my assumption was wrong'
        self._renameCurrentProject(newName=newName)

    def _createNewDiagramListener(self, documentType: UmlDocumentType):

        projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetCurrentPage())
        frameId: FrameId = projectPanel.createNewDocument(documentType=documentType)

        self._umlPubSubEngine.subscribe(messageType=UmlMessageType.FRAME_MODIFIED, frameId=frameId, listener=self._frameModifiedListener)
        self._indicateCurrentProjectModified()

    def _documentNameChangedListener(self, projectName: str):
        currentProjectName: str = self.currentProject.umlProject.fileName.stem
        assert currentProjectName == projectName, 'My assumption is wrong'
        self._indicateCurrentProjectModified()

    def _closeProjectListener(self):
        projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetCurrentPage())

        self._closeProject(projectPanel)

    def _getOpenProjectListener(self, callback: OpenProjectsCallback):
        """

        Args:
            callback:   Who to call with the payload
        """

        fileNames: PathList = PathList([])

        projectCount: int = self.GetPageCount()
        for idx in range(projectCount):
            projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetPage(idx))
            fileNames.append(projectPanel.umlProject.fileName)

        callback(fileNames)

    @property
    def _currentProjectPanel(self) -> UmlProjectPanel:
        projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetCurrentPage())

        return projectPanel

    @property
    def _currentProjectTitle(self) -> str:

        idx:          int = self.GetSelection()
        projectTitle: str = self.GetPageText(idx)
        return projectTitle

    def _renameCurrentProject(self, newName: str):

        idx: int = self.GetSelection()
        self.SetPageText(idx, newName)

    def _indicateCurrentProjectModified(self):

        idx:              int = self.GetSelection()
        projectTitle:     str = self.GetPageText(idx)
        if projectTitle.endswith(MODIFIED_INDICATOR):
            pass
        else:
            modifiedTitleStr: str = f'{projectTitle}{MODIFIED_INDICATOR}'

            # pageIndex: int = self.GetSelection()
            self.SetPageText(idx, modifiedTitleStr)

            projectPanel: UmlProjectPanel = self._currentProjectPanel
            projectPanel.umlProjectModified = True

    def _closeProject(self, projectPanel: UmlProjectPanel):
        """
        Close the project named in the project panel

        Args:
            projectPanel:  The named project panel

        TODO: refactor ths method around the comments I made
        ._askIfWeShouldSave()
        ._findCorrectPageIdx()
        ._removeProjectPanel()
        """
        #
        # ask if we should save it first as it has changes
        #
        if projectPanel.umlProjectModified is True:

            message: str = f'Project: {projectPanel.umlProject.fileName.stem} is modified.  Save it before closing?'
            askDialog: MessageDialog = MessageDialog(parent=None, message=message, caption='Please confirm', style=YES_NO | ICON_QUESTION)
            ans: int = askDialog.ShowModal()
            if ans == ID_YES:
                umlProjectIO: UmlProjectIO = UmlProjectIO(appPubSubEngine=self._appPubSubEngine)
                umlProjectIO.saveProject(umlProject=projectPanel.umlProject)

        projectName: str = str(projectPanel.umlProject.fileName)
        #
        #  Find it in the notebook
        #
        pageIdx: int = -1
        for idx in range(self.GetPageCount()):
            if self.GetPage(idx) == projectPanel:
                pageIdx = idx
                break
        #
        # If we found it close it
        #
        if pageIdx != -1:
            self.DeletePage(pageIdx)
            self.logger.info(f'Project closed: {projectName}')
            if self.GetPageCount() == 0:
                self._appPubSubEngine.sendMessage(MessageType.NO_OPEN_PROJECTS, APPLICATION_FRAME_ID)
        else:
            self.logger.warning(f'Developer error closing non-existing project: {projectPanel.umlProject.fileName}')

    def _deleteDiagramListener(self):
        """
        Deletes the currently visible diagram

        """
        projectPanel: UmlProjectPanel = cast(UmlProjectPanel, self.GetCurrentPage())
        diagramName: str = projectPanel.deleteCurrentDiagram()
        self._indicateCurrentProjectModified()
        self.logger.info(f'Diagram {diagramName} removed from project {projectPanel.umlProject.fileName}')

    def _requestFrameInformationListener(self, callback: Callable):

        from umlshapes.frames.UmlFrame import UmlFrame

        projectPanel: UmlProjectPanel = self._currentProjectPanel
        currentFrame: UmlFrame        = projectPanel.currentFrame

        size: Size = self.GetSize()

        documentType: UmlDocumentType = self._determineDocumentType(currentFrame)

        frameInfo: FrameInformation = FrameInformation(
            umlFrame=currentFrame,
            frameActive=True,
            selectedUmlShapes=currentFrame.selectedShapes,
            diagramTitle=projectPanel.currentDiagramName,
            diagramType=documentType,
            frameSize=FrameSize(width=size.width, height=size.height)
        )
        callback(frameInfo)

    def _determineDocumentType(self, currentFrame: UmlFrame) -> UmlDocumentType:
        """
        There must be a better way to do this

        Args:
            currentFrame:

        Returns:  The document type the frame hosts
        """
        from umlshapes.frames.ClassDiagramFrame import ClassDiagramFrame
        from umlshapes.frames.UseCaseDiagramFrame import UseCaseDiagramFrame
        from umlshapes.frames.SequenceDiagramFrame import SequenceDiagramFrame

        if isinstance(currentFrame, ClassDiagramFrame):
            documentType: UmlDocumentType = UmlDocumentType.CLASS_DOCUMENT
        elif isinstance(currentFrame, UseCaseDiagramFrame):
            documentType = UmlDocumentType.USE_CASE_DOCUMENT
        elif isinstance(currentFrame, SequenceDiagramFrame):
            documentType = UmlDocumentType.SEQUENCE_DOCUMENT
        else:
            assert False, 'Unknown document type'

        return documentType

    def _addShapeListener(self, umlShape: UmlShapeGenre | UmlLinkGenre):
        from umlshapes.frames.UmlFrame import UmlFrame

        projectPanel: UmlProjectPanel = self._currentProjectPanel
        currentFrame: UmlFrame        = projectPanel.currentFrame

        currentFrame.umlDiagram.AddShape(umlShape)
        umlShape.Show(True)

    def _extensionModifiedProjectListener(self):
        self._indicateCurrentProjectModified()

    def _refreshFrameListener(self):
        from umlshapes.frames.UmlFrame import UmlFrame

        projectPanel: UmlProjectPanel = self._currentProjectPanel
        currentFrame: UmlFrame        = projectPanel.currentFrame

        currentFrame.refresh()

    def _wiggleShapesListener(self):
        """
        Redraw and refresh shapes on the current active diagram frame.
        """
        from umlshapes.frames.UmlFrame import UmlFrame

        projectPanel: UmlProjectPanel = self._currentProjectPanel
        currentFrame: UmlFrame        = projectPanel.currentFrame

        currentFrame.redrawShapes()
        currentFrame.refresh()

    def _selectUmlShapesListener(self):
        """
        Select all UML shapes and links on the current diagram frame, then redraw.
        """
        from typing import Iterable
        from umlshapes.frames.UmlFrame import UmlFrame

        projectPanel: UmlProjectPanel = self._currentProjectPanel
        currentFrame: UmlFrame        = projectPanel.currentFrame

        shapes: Iterable = currentFrame.umlDiagram.shapes

        for s in shapes:
            if isinstance(s, UmlShapeGenre) is True:
                s.Select(True)
            elif isinstance(s, UmlLinkGenre) is True:
                s.Select(True)

        currentFrame.redrawShapes()
        currentFrame.refresh()

    def _getShapBoundariesListener(self, callback: ObjectBoundaryCallback):

        projectPanel: UmlProjectPanel = self._currentProjectPanel
        currentFrame: UmlFrame        = projectPanel.currentFrame

        ltrb:   Ltrb       = currentFrame.shapeBoundaries
        bounds: ShapeBoundaries = ShapeBoundaries(
            minX=ltrb.left,
            minY=ltrb.top,
            maxX=ltrb.right,
            maxY=ltrb.bottom
        )

        callback(bounds)

    def _deleteLinkListener(self, umlLink):

        projectPanel: UmlProjectPanel = self._currentProjectPanel
        currentFrame: UmlFrame        = projectPanel.currentFrame

        partialName:       str               = f'{type(umlLink)}'
        deleteLinkCommand: DeleteLinkCommand = DeleteLinkCommand(
            partialName=partialName,
            umlLink=umlLink,
            umlPubSubEngine=self._umlPubSubEngine
        )
        status = currentFrame.commandProcessor.Submit(deleteLinkCommand, storeIt=True)
        self.logger.info(f'Delete Link {partialName=} {status=}')

    def _createLinkListener(self, linkInformation: LinkInformation, callback: CreatedLinkCallback):

        projectPanel: UmlProjectPanel = self._currentProjectPanel
        currentFrame: UmlFrame        = projectPanel.currentFrame

        partialName: str = f'{type(linkInformation.linkType.value)}'

        path: UmlPositions = linkInformation.path

        lastIdx:      int         = len(path) - 1  # noqa
        fromPosition: UmlPosition = path[0]
        toPosition:   UmlPosition = path[lastIdx]
        path.remove(fromPosition)
        path.remove(toPosition)

        linkControlPositions: UmlPositions = UmlPositions([])
        for cp in path:
            linkControlPositions.append(cp)

        createLinkCommand: CreateLinkCommand = CreateLinkCommand(
            umlFrame=currentFrame,
            partialName=partialName,
            sourceShape=linkInformation.sourceShape,
            destinationShape=linkInformation.destinationShape,
            linkType=linkInformation.linkType,
            umlPubSubEngine=self._umlPubSubEngine,
            linkSourcePosition=fromPosition,
            linkDestinationPosition=toPosition,
            linkControlPositions=linkControlPositions

        )
        status = currentFrame.commandProcessor.Submit(createLinkCommand, storeIt=True)
        self.logger.info(f'Create Link {partialName=} {status=}')

        callback(createLinkCommand.umlLink)

    def _subscribeToApplicationMessages(self):
        """
        The application wants some services
        """
        self._appPubSubEngine.subscribe(messageType=MessageType.CURRENT_PROJECT_SAVED,
                                        uniqueId=NOTEBOOK_ID,
                                        listener=self._currentProjectSavedListener
                                        )
        self._appPubSubEngine.subscribe(messageType=MessageType.PROJECT_RENAMED,
                                        uniqueId=NOTEBOOK_ID,
                                        listener=self._projectRenamedListener
                                        )
        self._appPubSubEngine.subscribe(messageType=MessageType.CREATE_NEW_DIAGRAM,
                                        uniqueId=NOTEBOOK_ID,
                                        listener=self._createNewDiagramListener
                                        )
        self._appPubSubEngine.subscribe(messageType=MessageType.DOCUMENT_NAME_CHANGED,
                                        uniqueId=NOTEBOOK_ID,
                                        listener=self._documentNameChangedListener
                                        )
        self._appPubSubEngine.subscribe(messageType=MessageType.CLOSE_PROJECT,
                                        uniqueId=NOTEBOOK_ID,
                                        listener=self._closeProjectListener
                                        )

        self._appPubSubEngine.subscribe(messageType=MessageType.DELETE_DIAGRAM,
                                        uniqueId=NOTEBOOK_ID,
                                        listener=self._deleteDiagramListener
                                        )

        self._appPubSubEngine.subscribe(messageType=MessageType.GET_OPEN_PROJECTS,
                                        uniqueId=NOTEBOOK_ID,
                                        listener=self._getOpenProjectListener)

    def _subscribeToExtensionsMessages(self):
        """
        The diagrammer extensions wants some services
        """
        self._extensionsPubSub.subscribe(messageType=ExtensionsMessageType.REQUEST_FRAME_INFORMATION,  listener=self._requestFrameInformationListener)
        self._extensionsPubSub.subscribe(messageType=ExtensionsMessageType.ADD_SHAPE,                  listener=self._addShapeListener)
        self._extensionsPubSub.subscribe(messageType=ExtensionsMessageType.EXTENSION_MODIFIED_PROJECT, listener=self._extensionModifiedProjectListener)
        self._extensionsPubSub.subscribe(messageType=ExtensionsMessageType.REFRESH_FRAME,              listener=self._refreshFrameListener)
        self._extensionsPubSub.subscribe(messageType=ExtensionsMessageType.WIGGLE_SHAPES,              listener=self._wiggleShapesListener)
        self._extensionsPubSub.subscribe(messageType=ExtensionsMessageType.SELECT_UML_SHAPES,          listener=self._selectUmlShapesListener)

        self._extensionsPubSub.subscribe(ExtensionsMessageType.GET_SHAPE_BOUNDARIES,    listener=self._getShapBoundariesListener)
        self._extensionsPubSub.subscribe(ExtensionsMessageType.DELETE_LINK,             listener=self._deleteLinkListener)
        self._extensionsPubSub.subscribe(ExtensionsMessageType.CREATE_LINK,             listener=self._createLinkListener)
