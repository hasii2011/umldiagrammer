
from typing import Dict
from typing import List
from typing import cast
from typing import NewType
from typing import Optional

from logging import Logger
from logging import getLogger

from dataclasses import dataclass

from wx import GetMousePosition
from wx import ICON_ERROR
from wx import ICON_WARNING
from wx import OK
from wx import Point

from wx import Command
from wx import MessageDialog

from codeallybasic.SingletonV3 import SingletonV3

from umlmodel.enumerations.LinkType import LinkType
from umlmodel.Interface import Interfaces

from umlshapes.shapes.UmlActor import UmlActor
from umlshapes.shapes.UmlNote import UmlNote
from umlshapes.shapes.UmlClass import UmlClass
from umlshapes.shapes.UmlText import UmlText
from umlshapes.shapes.UmlUseCase import UmlUseCase

from umlshapes.frames.UmlFrame import UmlFrame
from umlshapes.frames.ClassDiagramFrame import ClassDiagramFrame
from umlshapes.frames.DiagramFrame import FrameId
from umlshapes.frames.SequenceDiagramFrame import SequenceDiagramFrame

from umlshapes.sd.SDFragmentOperator import SDFragmentOperator
from umlshapes.sd.SDMessageCreationHandler import SDMessageCreationHandler
from umlshapes.sd.SDMessageType import SDMessageType
from umlshapes.sd.UmlSDCombinedFragment import UmlSDCombinedFragment
from umlshapes.sd.eventhandlers.UmlSDLifeLineEventHandler import LifeLineClickDetails

from umlshapes.types.UmlPosition import UmlPosition

from umlshapes.commands.CreateLinkCommand import CreateLinkCommand
from umlshapes.commands.CreateUmlNoteCommand import CreateUmlNoteCommand
from umlshapes.commands.CreateUmlClassCommand import CreateUmlClassCommand
from umlshapes.commands.CreateUmlTextCommand import CreateUmlTextCommand
from umlshapes.commands.CreateUmlActorCommand import CreateUmlActorCommand
from umlshapes.commands.CreateUmlUseCaseCommand import CreateUmlUseCaseCommand
from umlshapes.commands.CommandCreateSDInstance import CommandCreateSDInstance
from umlshapes.commands.CommandCreateLollipopInterface import CommandCreateLollipopInterface
from umlshapes.commands.CommandCreateSDCombinedFragment import CommandCreateSDCombinedFragment
from umlshapes.commands.LollipopCreationInfo import LollipopCreationInfo

from umldiagrammer.UIAction import UIAction
from umldiagrammer.UIIdentifiers import UIIdentifiers

from umldiagrammer.DiagrammerTypes import UmlShapeGenre
from umldiagrammer.DiagrammerTypes import APPLICATION_FRAME_ID
from umldiagrammer.DiagrammerTypes import ACTION_SUPERVISOR_ID

from umldiagrammer.preferences.DiagrammerPreferences import DiagrammerPreferences

from umldiagrammer.pubsubengine.MessageType import MessageType
from umldiagrammer.pubsubengine.IAppPubSubEngine import IAppPubSubEngine

from umlshapes.pubsubengine.UmlMessageType import UmlMessageType
from umlshapes.pubsubengine.IUmlPubSubEngine import IUmlPubSubEngine

CLICK:       str = 'Click'
LOCATION:    str = f'{CLICK} to place the new'
ON:          str = f'{CLICK} on the'
INSIDE:      str = f'{CLICK} inside the lifeline of the'
STICKY_HINT: str = '(Esc or Arrow to finish)'

MESSAGES: Dict[UIAction, str] = {
    UIAction.SELECTOR:                     'Ready',
    UIAction.NEW_CLASS:                    f'{LOCATION} class',
    UIAction.NEW_NOTE:                     f'{LOCATION} note',
    UIAction.NEW_ACTOR:                    f'{LOCATION} actor',
    UIAction.NEW_TEXT:                     f'{LOCATION} text',
    UIAction.NEW_USECASE:                  f'{LOCATION} case',
    UIAction.NEW_SD_INSTANCE:              f'{LOCATION} instance',
    UIAction.NEW_SD_MESSAGE:               f'{INSIDE} caller',
    UIAction.NEW_SD_MSG_SYNCHRONOUS:       f'Synchronous Message: Click on source lifeline {STICKY_HINT}',
    UIAction.NEW_SD_MSG_ASYNCHRONOUS:      f'Asynchronous Message: Click on source lifeline {STICKY_HINT}',
    UIAction.NEW_SD_MSG_RETURN:            f'Return Message: Click on source lifeline {STICKY_HINT}',
    UIAction.NEW_SD_MSG_LOST:              f'Lost Message: Click on source lifeline {STICKY_HINT}',
    UIAction.NEW_SD_MSG_FOUND:             f'Found Message: Click destination lifeline or click diagram first for origin {STICKY_HINT}',
    UIAction.NEW_SD_FRAGMENT_LOOP:         f'Loop Fragment (loop): Click on sequence diagram to place {STICKY_HINT}',
    UIAction.NEW_SD_FRAGMENT_ALT:          f'If / Else Fragment (alt): Click on sequence diagram to place {STICKY_HINT}',
    UIAction.NEW_SD_FRAGMENT_OPT:          f'Optional Fragment (opt): Click on sequence diagram to place {STICKY_HINT}',
    UIAction.NEW_SD_FRAGMENT_PAR:          f'Parallel Fragment (par): Click on sequence diagram to place {STICKY_HINT}',
    UIAction.NEW_SD_FRAGMENT_BREAK:        f'Break Fragment (break): Click on sequence diagram to place {STICKY_HINT}',
    UIAction.NEW_SD_FRAGMENT_CRITICAL:     f'Critical Fragment (critical): Click on sequence diagram to place {STICKY_HINT}',
    UIAction.DESTINATION_SD_MESSAGE:       f'{INSIDE} message implementer',
    UIAction.NEW_IMPLEMENT_LINK:           f'{ON} interface implementor',
    UIAction.NEW_INHERIT_LINK:             f'{ON} subclass',
    UIAction.NEW_AGGREGATION_LINK:         f'{ON} aggregator',
    UIAction.NEW_COMPOSITION_LINK:         f'{ON} composer',
    UIAction.NEW_ASSOCIATION_LINK:         f'{ON} source of the association',
    UIAction.NEW_NOTE_LINK:                f'{ON} note',
    UIAction.DESTINATION_IMPLEMENT_LINK:   f'{ON} interface',
    UIAction.DESTINATION_INHERIT_LINK:     f'{ON} base class',
    UIAction.DESTINATION_AGGREGATION_LINK: f'{ON} "aggregated" class',
    UIAction.DESTINATION_COMPOSITION_LINK: f'{ON} "composed" class',
    UIAction.DESTINATION_ASSOCIATION_LINK: f'{ON} destination of the association',
    UIAction.DESTINATION_NOTE_LINK:        f'{ON} class',
}

SD_MESSAGE_ACTION_PREFIXES: Dict[UIAction, str] = {
    UIAction.NEW_SD_MSG_SYNCHRONOUS:  'Synchronous Message',
    UIAction.NEW_SD_MSG_ASYNCHRONOUS: 'Asynchronous Message',
    UIAction.NEW_SD_MSG_RETURN:       'Return Message',
    UIAction.NEW_SD_MSG_LOST:         'Lost Message',
    UIAction.NEW_SD_MSG_FOUND:        'Found Message',
}

SD_MESSAGE_ACTION_TO_TYPE: Dict[UIAction, SDMessageType] = {
    UIAction.NEW_SD_MSG_SYNCHRONOUS:  SDMessageType.SYNCHRONOUS,
    UIAction.NEW_SD_MSG_ASYNCHRONOUS: SDMessageType.ASYNCHRONOUS,
    UIAction.NEW_SD_MSG_RETURN:       SDMessageType.RETURN,
    UIAction.NEW_SD_MSG_LOST:         SDMessageType.LOST,
    UIAction.NEW_SD_MSG_FOUND:        SDMessageType.FOUND,
}

SD_FRAGMENT_ACTION_TO_OPERATOR: Dict[UIAction, SDFragmentOperator] = {
    UIAction.NEW_SD_FRAGMENT_LOOP:     SDFragmentOperator.LOOP,
    UIAction.NEW_SD_FRAGMENT_ALT:      SDFragmentOperator.ALT,
    UIAction.NEW_SD_FRAGMENT_OPT:      SDFragmentOperator.OPT,
    UIAction.NEW_SD_FRAGMENT_PAR:      SDFragmentOperator.PAR,
    UIAction.NEW_SD_FRAGMENT_BREAK:    SDFragmentOperator.BREAK,
    UIAction.NEW_SD_FRAGMENT_CRITICAL: SDFragmentOperator.CRITICAL,
}

NONE_UML_OBJECT: UmlShapeGenre = cast(UmlShapeGenre, None)
NO_ACTIVE_FRAME: UmlFrame      = cast(UmlFrame, None)

UIActions = NewType('UIActions', List[UIAction])

SD_STICKY_ACTIONS: UIActions = UIActions(
    list(SD_MESSAGE_ACTION_TO_TYPE.keys()) + list(SD_FRAGMENT_ACTION_TO_OPERATOR.keys())
)

UI_ACTION_TO_TOOL_ID: Dict[UIAction, int] = {
    UIAction.SELECTOR:                    UIIdentifiers.ID_ARROW,
    UIAction.NEW_CLASS:                   UIIdentifiers.ID_CLASS,
    UIAction.NEW_NOTE:                    UIIdentifiers.ID_NOTE,
    UIAction.NEW_ACTOR:                   UIIdentifiers.ID_ACTOR,
    UIAction.NEW_TEXT:                    UIIdentifiers.ID_TEXT,
    UIAction.NEW_USECASE:                 UIIdentifiers.ID_USECASE,
    UIAction.NEW_INHERIT_LINK:            UIIdentifiers.ID_RELATIONSHIP_INHERITANCE,
    UIAction.NEW_IMPLEMENT_LINK:          UIIdentifiers.ID_RELATIONSHIP_REALIZATION,
    UIAction.NEW_COMPOSITION_LINK:        UIIdentifiers.ID_RELATIONSHIP_COMPOSITION,
    UIAction.NEW_AGGREGATION_LINK:        UIIdentifiers.ID_RELATIONSHIP_AGGREGATION,
    UIAction.NEW_ASSOCIATION_LINK:        UIIdentifiers.ID_RELATIONSHIP_ASSOCIATION,
    UIAction.NEW_NOTE_LINK:               UIIdentifiers.ID_RELATIONSHIP_NOTE,
    UIAction.NEW_SD_INSTANCE:             UIIdentifiers.ID_SD_INSTANCE,
}

# list of actions which are source events
SOURCE_ACTIONS: UIActions = UIActions([
    UIAction.NEW_IMPLEMENT_LINK,
    UIAction.NEW_INHERIT_LINK,
    UIAction.NEW_AGGREGATION_LINK,
    UIAction.NEW_COMPOSITION_LINK,
    UIAction.NEW_ASSOCIATION_LINK,
    UIAction.NEW_NOTE_LINK,
])

# list of actions which are destination events
DESTINATION_ACTIONS: UIActions = UIActions([
    UIAction.DESTINATION_IMPLEMENT_LINK,
    UIAction.DESTINATION_INHERIT_LINK,
    UIAction.DESTINATION_AGGREGATION_LINK,
    UIAction.DESTINATION_COMPOSITION_LINK,
    UIAction.DESTINATION_ASSOCIATION_LINK,
    UIAction.DESTINATION_NOTE_LINK,
])

# a dictionary of the next action to select
NEXT_ACTION: Dict[UIAction, UIAction] = {
    UIAction.SELECTOR:                 UIAction.SELECTOR,
    UIAction.NEW_CLASS:                UIAction.SELECTOR,
    UIAction.NEW_NOTE:                 UIAction.SELECTOR,
    UIAction.NEW_IMPLEMENT_LINK:          UIAction.DESTINATION_IMPLEMENT_LINK,
    UIAction.NEW_INHERIT_LINK:            UIAction.DESTINATION_INHERIT_LINK,
    UIAction.NEW_AGGREGATION_LINK:        UIAction.DESTINATION_AGGREGATION_LINK,
    UIAction.NEW_COMPOSITION_LINK:        UIAction.DESTINATION_COMPOSITION_LINK,
    UIAction.NEW_ASSOCIATION_LINK:        UIAction.DESTINATION_ASSOCIATION_LINK,
    UIAction.NEW_NOTE_LINK:               UIAction.DESTINATION_NOTE_LINK,
    UIAction.DESTINATION_IMPLEMENT_LINK:  UIAction.SELECTOR,

    UIAction.DESTINATION_INHERIT_LINK:     UIAction.SELECTOR,
    UIAction.DESTINATION_AGGREGATION_LINK: UIAction.SELECTOR,
    UIAction.DESTINATION_COMPOSITION_LINK: UIAction.SELECTOR,
    UIAction.DESTINATION_ASSOCIATION_LINK: UIAction.SELECTOR,
    UIAction.DESTINATION_NOTE_LINK:        UIAction.SELECTOR,
    UIAction.NEW_ACTOR:                    UIAction.SELECTOR,
    UIAction.NEW_USECASE:                  UIAction.SELECTOR,

    UIAction.NEW_SD_INSTANCE: UIAction.SELECTOR,
    UIAction.NEW_SD_MESSAGE:  UIAction.SELECTOR,
}

UML_RELATIONSHIP_ACTIONS: UIActions = UIActions([
    UIAction.NEW_INHERIT_LINK,
    UIAction.NEW_AGGREGATION_LINK,
    UIAction.NEW_COMPOSITION_LINK,
    UIAction.NEW_IMPLEMENT_LINK,
    UIAction.NEW_ASSOCIATION_LINK,
])

UML_RELATIONSHIP_LINK_ACTIONS: UIActions = UIActions([
    UIAction.DESTINATION_IMPLEMENT_LINK,
    UIAction.DESTINATION_INHERIT_LINK,
    UIAction.DESTINATION_AGGREGATION_LINK,
    UIAction.DESTINATION_COMPOSITION_LINK,
    UIAction.DESTINATION_ASSOCIATION_LINK,
])

UI_ACTION_TO_LINK_TYPE: Dict[UIAction, LinkType] = {
    UIAction.DESTINATION_IMPLEMENT_LINK:     LinkType.INTERFACE,
    UIAction.DESTINATION_INHERIT_LINK:       LinkType.INHERITANCE,
    UIAction.DESTINATION_AGGREGATION_LINK:   LinkType.AGGREGATION,
    UIAction.DESTINATION_COMPOSITION_LINK:   LinkType.COMPOSITION,
    UIAction.DESTINATION_ASSOCIATION_LINK:   LinkType.ASSOCIATION,
    UIAction.DESTINATION_NOTE_LINK:          LinkType.NOTELINK,
}


@dataclass
class ValidationResult:
    isValid:      bool = True
    errorMessage: str = ''


class ActionSupervisor(metaclass=SingletonV3):
    """
    This class handles the user interactions with the frames.  Thus shapes are created
    here (via Commands)
    """
    def __init__(self, appPubSubEngine: IAppPubSubEngine, umlPubSubEngine: IUmlPubSubEngine):

        self._appPubSubEngine: IAppPubSubEngine = appPubSubEngine
        self._umlPubSubEngine: IUmlPubSubEngine = umlPubSubEngine

        self.logger:       Logger                = getLogger(__name__)
        self._preferences: DiagrammerPreferences = DiagrammerPreferences()

        self._currentAction:           UIAction = UIAction.SELECTOR
        self._currentActionPersistent: bool     = False
        self._oldAction:               UIAction = UIAction.SELECTOR
        self._lastSelectedSDAction:    UIAction = UIAction.NEW_SD_MSG_SYNCHRONOUS

        self._source:      UmlShapeGenre = NONE_UML_OBJECT
        self._destination: UmlShapeGenre = NONE_UML_OBJECT

        self._activeFrame:       UmlFrame                                = NO_ACTIVE_FRAME
        self._sdMessageHandlers: Dict[FrameId, SDMessageCreationHandler] = {}

        self._appPubSubEngine.subscribe(
            messageType=MessageType.ACTIVE_DOCUMENT_CHANGED,
            uniqueId=ACTION_SUPERVISOR_ID,
            listener=self._activeDocumentChangedListener
        )

    @property
    def activeSDAction(self) -> UIAction:
        return self._lastSelectedSDAction

    @property
    def currentAction(self) -> UIAction:
        return self._currentAction

    @currentAction.setter
    def currentAction(self, action: UIAction):
        """
        This tells the action handler which action to do for the next doAction call.

        Args:
            action:  the action from UIAction enumeration
        """
        self.logger.info(f'Set current action to: {action}')

        resolvedAction: UIAction = action
        if action == UIAction.NEW_SD_MESSAGE:
            resolvedAction = self._lastSelectedSDAction

        if resolvedAction in SD_STICKY_ACTIONS:
            self._activateSDStickyAction(sdAction=resolvedAction)
            return

        self._disableAllSDMessageHandlers()

        if self._currentAction == resolvedAction:
            self._currentActionPersistent = True
        else:
            self._currentAction = resolvedAction
            self._currentActionPersistent = False

        if resolvedAction in UI_ACTION_TO_TOOL_ID:
            self._selectTool(UI_ACTION_TO_TOOL_ID[resolvedAction])

        msg: str = MESSAGES[self._currentAction]
        self._setStatusText(msg)

    def cancelCurrentAction(self):
        """
        Cancel any active or sticky action and return to the selection arrow tool.
        """
        self._source = NONE_UML_OBJECT
        self._destination = NONE_UML_OBJECT
        self._currentActionPersistent = False
        self._disableAllSDMessageHandlers()
        self._cancelAction(msg=MESSAGES[UIAction.SELECTOR])

    def resolveStatusMessage(self, message: str) -> str:
        """
        Coordinate status bar messages emitted by SDMessageCreationHandler so sticky
        SD message creation restores its prompt after each created message and prefixes
        in-progress lifeline step instructions with the active message type.
        When sticky SD creation is disabled, completing a message resets to the selector tool.
        """
        if self._currentAction in SD_MESSAGE_ACTION_TO_TYPE:
            if message == '':
                if self._currentActionPersistent is False:
                    self._currentAction = UIAction.SELECTOR
                    self._disableAllSDMessageHandlers()
                    self._selectActionSelectorTool()
                    return MESSAGES[UIAction.SELECTOR]
                return MESSAGES[self._currentAction]
            prefix: str = SD_MESSAGE_ACTION_PREFIXES[self._currentAction]
            if not message.startswith(prefix):
                return f'{prefix}: {message}'
        return message

    def registerNewFrame(self, frameId: FrameId):
        """
        We handle when the frame is clicked on or a shape is clicked on

        Args:
            frameId:

        """
        self._umlPubSubEngine.subscribe(messageType=UmlMessageType.FRAME_LEFT_CLICK,    frameId=frameId, listener=self._frameClickListener)
        self._umlPubSubEngine.subscribe(messageType=UmlMessageType.UML_SHAPE_SELECTED,  frameId=frameId, listener=self._shapeSelectedListener)
        self._umlPubSubEngine.subscribe(messageType=UmlMessageType.CREATE_LOLLIPOP,     frameId=frameId, listener=self._createLollipopInterfaceListener)
        self._umlPubSubEngine.subscribe(messageType=UmlMessageType.SD_LIFELINE_CLICKED, frameId=frameId, listener=self._sdLifeLineClickedListener)

    def doAction(self, umlFrame: UmlFrame, umlPosition: UmlPosition):
        """
        Do the current action at coordinates x, y.

        Args:
            umlFrame:    The frame we are acting on
            umlPosition: Clicked canvas coordinates
        """
        self.logger.debug(f'doAction: {self._currentAction}  {UIAction.SELECTOR=}')

        currentAction: UIAction = self._currentAction
        cmd:           Command  = cast(Command, None)

        match currentAction:
            case UIAction.SELECTOR:
                self._resetStatusText()
                self._resetToActionSelector()
            case UIAction.NEW_CLASS:
                if self._isThisLegalClassDiagramAction(umlFrame=umlFrame) is True:
                    self.logger.info(f'Create Class on frame: {umlFrame.id} at {umlPosition=}')

                    cmd = CreateUmlClassCommand(
                        umlFrame=umlFrame,
                        umlPosition=umlPosition,
                        umlPubSubEngine=self._umlPubSubEngine
                    )
            case UIAction.NEW_NOTE:
                if self._isThisLegalClassDiagramAction(umlFrame=umlFrame) is True:
                    cmd = CreateUmlNoteCommand(
                        umlFrame=umlFrame,
                        umlPosition=umlPosition,
                        umlPubSubEngine=self._umlPubSubEngine
                    )
            case UIAction.NEW_TEXT:
                cmd = CreateUmlTextCommand(
                    umlFrame=umlFrame,
                    umlPosition=umlPosition,
                    umlPubSubEngine=self._umlPubSubEngine
                )
            case UIAction.NEW_ACTOR:
                if self._isThisLegalUseCaseDiagramAction(umlFrame=umlFrame) is True:
                    cmd = CreateUmlActorCommand(
                        umlFrame=umlFrame,
                        umlPosition=umlPosition,
                        umlPubSubEngine=self._umlPubSubEngine
                    )
            case UIAction.NEW_USECASE:
                if self._isThisLegalUseCaseDiagramAction(umlFrame=umlFrame) is True:
                    cmd = CreateUmlUseCaseCommand(
                        umlFrame=umlFrame,
                        umlPosition=umlPosition,
                        umlPubSubEngine=self._umlPubSubEngine
                    )
            case UIAction.NEW_SD_INSTANCE:
                if self._isThisLegalSequenceDiagramAction(umlFrame=umlFrame) is True:
                    sdFrame: SequenceDiagramFrame = cast(SequenceDiagramFrame, umlFrame)
                    cmd = CommandCreateSDInstance(
                        umlFrame=sdFrame,
                        umlPosition=umlPosition,
                        umlPubSubEngine=self._umlPubSubEngine
                    )
            case (
                UIAction.NEW_SD_FRAGMENT_LOOP
                | UIAction.NEW_SD_FRAGMENT_ALT
                | UIAction.NEW_SD_FRAGMENT_OPT
                | UIAction.NEW_SD_FRAGMENT_PAR
                | UIAction.NEW_SD_FRAGMENT_BREAK
                | UIAction.NEW_SD_FRAGMENT_CRITICAL
            ):
                if self._isThisLegalSequenceDiagramAction(umlFrame=umlFrame) is True:
                    fragmentFrame: SequenceDiagramFrame = cast(SequenceDiagramFrame, umlFrame)
                    operator: SDFragmentOperator = SD_FRAGMENT_ACTION_TO_OPERATOR[currentAction]
                    cmd = CommandCreateSDCombinedFragment(
                        umlFrame=fragmentFrame,
                        umlPosition=umlPosition,
                        operator=operator
                    )
            case (
                UIAction.NEW_SD_MESSAGE
                | UIAction.NEW_SD_MSG_SYNCHRONOUS
                | UIAction.NEW_SD_MSG_ASYNCHRONOUS
                | UIAction.NEW_SD_MSG_RETURN
                | UIAction.NEW_SD_MSG_LOST
                | UIAction.NEW_SD_MSG_FOUND
            ):
                pass

        if cmd is not None:
            self._resetToActionSelector()
            submitStatus: bool = umlFrame.commandProcessor.Submit(command=cmd, storeIt=True)
            self.logger.debug(f'Create command submission status: {submitStatus}')
            if self._currentActionPersistent is True:
                self._setStatusText(MESSAGES[self._currentAction])
            else:
                self._resetStatusText()

    def _activateSDStickyAction(self, sdAction: UIAction):

        self._lastSelectedSDAction = sdAction
        activeFrame: UmlFrame = self._activeFrame

        if not isinstance(activeFrame, SequenceDiagramFrame):
            self._currentActionPersistent = False
            self._disableAllSDMessageHandlers()
            self._displaySequenceDiagramRequiredError()
            self._cancelAction(msg=MESSAGES[UIAction.SELECTOR])
            return

        self._currentAction = sdAction
        self._currentActionPersistent = self._preferences.stickySDCreation
        self._selectTool(UIIdentifiers.ID_SD_MESSAGE)

        if sdAction in SD_MESSAGE_ACTION_TO_TYPE:
            msgType: SDMessageType = SD_MESSAGE_ACTION_TO_TYPE[sdAction]
            handler: SDMessageCreationHandler = self._getSDMessageHandler(sequenceDiagramFrame=activeFrame)
            handler.messageType = msgType
            handler.enableMessageCreation = True
        else:
            self._disableAllSDMessageHandlers()

        self._setStatusText(MESSAGES[self._currentAction])

    def _sdLifeLineClickedListener(self, clickDetails: LifeLineClickDetails):

        if self._currentAction in SD_FRAGMENT_ACTION_TO_OPERATOR or self._currentAction == UIAction.NEW_SD_INSTANCE:
            sdFrame: Optional[SequenceDiagramFrame] = cast(Optional[SequenceDiagramFrame], clickDetails.lifeLine.GetCanvas())
            if sdFrame is not None:
                self.doAction(umlFrame=sdFrame, umlPosition=clickDetails.clickPosition)

    def _createLollipopInterfaceListener(
        self,
        requestingFrame:    ClassDiagramFrame,
        requestingUmlClass: UmlClass,
        interfaces:         Interfaces,
        perimeterPoint:     UmlPosition
    ):
        """
        Listener subscribed to UmlMessageType.CREATE_LOLLIPOP directly from the diagram frame.
        """
        lollipopCreationInfo: LollipopCreationInfo = LollipopCreationInfo(
            requestingFrame=requestingFrame,
            requestingUmlClass=requestingUmlClass,
            interfaces=interfaces,
            perimeterPoint=perimeterPoint
        )
        self._createLollipopInterface(lollipopCreationInfo=lollipopCreationInfo)

    def _createLollipopInterface(self, lollipopCreationInfo: LollipopCreationInfo):
        """
        Submits CommandCreateLollipopInterface to the requesting frame's command processor.

        Args:
            lollipopCreationInfo:
        """
        umlFrame: UmlFrame = lollipopCreationInfo.requestingFrame
        command: CommandCreateLollipopInterface = CommandCreateLollipopInterface(
            umlPubSubEngine=self._umlPubSubEngine,
            creationInfo=lollipopCreationInfo
        )

        self._resetToActionSelector()
        submitStatus: bool = umlFrame.commandProcessor.Submit(command=command, storeIt=True)
        self.logger.debug(f'Create command submission status: {submitStatus}')

    def _activeDocumentChangedListener(self, activeFrame: UmlFrame):
        self.logger.debug(f'{activeFrame.id=}')
        self._activeFrame = activeFrame
        if self._currentAction != UIAction.SELECTOR:
            self.cancelCurrentAction()

    def _frameClickListener(self, frame: UmlFrame, umlPosition: UmlPosition):
        self.logger.debug(f'{frame.id=} {umlPosition=}')
        self.doAction(umlFrame=frame, umlPosition=umlPosition)

    def _shapeSelectedListener(self, umlShape):
        self.logger.debug(f'{self._currentAction=} {umlShape}')

        assert umlShape is not None, 'This should not happen since shape layer sent this message'

        if self._currentAction in SOURCE_ACTIONS:
            self._attemptSourceAction(umlShape)
        elif self._currentAction in DESTINATION_ACTIONS:
            self._attemptDestinationAction(umlShape=umlShape)
        elif self._currentAction in SD_FRAGMENT_ACTION_TO_OPERATOR:
            if isinstance(umlShape, UmlSDCombinedFragment):
                sdFrame: Optional[SequenceDiagramFrame] = cast(Optional[SequenceDiagramFrame], umlShape.GetCanvas())
                if sdFrame is not None:
                    clientPoint:     Point = sdFrame.ScreenToClient(GetMousePosition())
                    unscrolledPoint: Point = sdFrame.CalcUnscrolledPosition(clientPoint)
                    self.doAction(
                        umlFrame=sdFrame,
                        umlPosition=UmlPosition(x=unscrolledPoint.x, y=unscrolledPoint.y)
                    )
            return
        elif self._shouldIgnoreShapeSelection() is True:
            return
        else:
            self._setStatusText('Error : Action not supported by the Action Handler')
            return

        self._setStatusText(MESSAGES[self._currentAction])

    def _shouldIgnoreShapeSelection(self) -> bool:
        """
        Return True when shape selection events should be ignored for the
        active action (SD message mode, SD instance placement, or selector).
        """
        if self._currentAction in SD_MESSAGE_ACTION_TO_TYPE:
            return True
        if self._currentAction in [UIAction.NEW_SD_INSTANCE, UIAction.SELECTOR]:
            return True
        return False

    def _resetStatusText(self):
        self._setStatusText('')

    def _setStatusText(self, msg: str):
        self._appPubSubEngine.sendMessage(messageType=MessageType.UPDATE_APPLICATION_STATUS_MSG, uniqueId=APPLICATION_FRAME_ID, message=msg)

    def _isThisLegalUseCaseDiagramAction(self, umlFrame) -> bool:

        from umlshapes.frames.UseCaseDiagramFrame import UseCaseDiagramFrame
        if isinstance(umlFrame, UseCaseDiagramFrame):
            return True
        else:
            self._displayError(title='Please create a use case diagram.', message='A use case symbol can only be added to a use case diagram.')
            return False

    def _isThisLegalClassDiagramAction(self, umlFrame) -> bool:

        if isinstance(umlFrame, ClassDiagramFrame):
            return True
        else:
            self._displayError(title='Please create a class diagram.', message='This symbol can only be added to a class diagram.')
            return False

    def _isThisLegalSequenceDiagramAction(self, umlFrame: UmlFrame) -> bool:
        if isinstance(umlFrame, SequenceDiagramFrame):
            return True
        else:
            self._displaySequenceDiagramRequiredError()
            return False

    def _displaySequenceDiagramRequiredError(self):
        self._displayError(
            title='Please create a sequence diagram.',
            message='A sequence diagram symbol can only be added to a sequence diagram.'
        )

    def _getSDMessageHandler(self, sequenceDiagramFrame: SequenceDiagramFrame) -> SDMessageCreationHandler:
        frameId: FrameId = sequenceDiagramFrame.id
        if frameId not in self._sdMessageHandlers:
            self._sdMessageHandlers[frameId] = SDMessageCreationHandler(
                sequenceDiagramFrame=sequenceDiagramFrame,
                umlPubSubEngine=self._umlPubSubEngine
            )
        return self._sdMessageHandlers[frameId]

    def _disableAllSDMessageHandlers(self):
        for handler in self._sdMessageHandlers.values():
            if handler.enableMessageCreation is True:
                handler.enableMessageCreation = False

    def _displayError(self, title: str, message: str):

        with MessageDialog(parent=None, message=message, caption=title, style=OK | ICON_ERROR) as dlg:
            dlg.ShowModal()

    def _resetToActionSelector(self):
        """
        For non-persistent tools
        """
        if self._currentAction not in SD_MESSAGE_ACTION_TO_TYPE:
            self._disableAllSDMessageHandlers()
        if not self._currentActionPersistent:
            self._currentAction = UIAction.SELECTOR
            self._selectTool(UIIdentifiers.ID_ARROW)

    def _selectTool(self, toolId: int):
        """
        Select the tool of given ID from the toolbar, and deselect the others.

        Args:
            toolId:  The tool id
        """
        self._appPubSubEngine.sendMessage(MessageType.SELECT_TOOL, uniqueId=APPLICATION_FRAME_ID, toolId=toolId)

    def _attemptSourceAction(self, umlShape: UmlShapeGenre):
        """

        Args:
            umlShape: The shape the user clicked on

        """
        result: ValidationResult = self._validateSourceAction(umlShape=umlShape)
        if result.isValid is True:
            if self._currentActionPersistent:
                self._oldAction = self._currentAction
            self._currentAction = NEXT_ACTION[self._currentAction]

            self.logger.debug(f'Save source - shape {umlShape}')
            self._source    = umlShape
        else:
            with MessageDialog(parent=None, message=result.errorMessage, caption='Invalid Source', style=OK | ICON_WARNING) as dlg:
                dlg.ShowModal()

            self._cancelAction(msg='Invalid Source')

    def _attemptDestinationAction(self, umlShape: UmlShapeGenre):
        """
        We either create link or show a warning message
        Args:
            umlShape:
        """
        result: ValidationResult = self._validateDestinationAction(umlShape=umlShape)
        if result.isValid is True:
            self._destination = umlShape

            command:  CreateLinkCommand = self._createLinkCommand()
            umlFrame: UmlFrame          = self._source.umlFrame

            umlFrame.commandProcessor.Submit(command=command, storeIt=True)

            self._source = NONE_UML_OBJECT
            self._destination = NONE_UML_OBJECT

            if self._currentActionPersistent:
                self._currentAction = self._oldAction
            else:
                self._currentAction = UIAction.SELECTOR
                self._selectActionSelectorTool()
        else:
            with MessageDialog(parent=None, message=result.errorMessage, caption='Invalid Destination', style=OK | ICON_WARNING) as dlg:
                dlg.ShowModal()

            self._cancelAction(msg='Invalid Destination')

    def _validateSourceAction(self, umlShape: UmlShapeGenre) -> ValidationResult:

        result: ValidationResult = ValidationResult()

        if self._currentAction == UIAction.NEW_NOTE_LINK and not isinstance(umlShape, UmlNote):
            result.isValid      = False
            result.errorMessage = 'Source of note link must be a note'
        elif self._currentAction == UIAction.NEW_ASSOCIATION_LINK and isinstance(umlShape, UmlActor):
            pass
        elif self._currentAction in UML_RELATIONSHIP_ACTIONS:
            if not isinstance(umlShape, UmlShapeGenre):
                result.isValid      = False
                result.errorMessage = 'UML relationships must start at a class'

        return result

    def _validateDestinationAction(self, umlShape: UmlShapeGenre) -> ValidationResult:
        """
        For links that do not belong in a class diagram we do nothing and just
        return and error

        Args:
            umlShape:

        Returns:  The results of the validation
        """

        result: ValidationResult = ValidationResult()

        if self._currentAction == UIAction.DESTINATION_ASSOCIATION_LINK and isinstance(umlShape, UmlUseCase):
            pass
        elif self._currentAction in UML_RELATIONSHIP_LINK_ACTIONS:
            if not isinstance(umlShape, UmlClass):
                result.isValid      = False
                result.errorMessage = 'UML relationships must end at a class'
        elif self._currentAction == UIAction.DESTINATION_NOTE_LINK and (isinstance(umlShape, UmlNote) or isinstance(umlShape, UmlText)):
            result.isValid = False
            result.errorMessage = 'Note to Note or Note to Text\nassociations not allowed'

        return result

    def _cancelAction(self, msg: str):

        self.logger.debug(f'{msg}')
        self._currentAction = UIAction.SELECTOR
        self._selectActionSelectorTool()
        self._setStatusText(f'{msg}')

    def _selectActionSelectorTool(self):
        self._selectTool(UIIdentifiers.ID_ARROW)

    def _createLinkCommand(self) -> CreateLinkCommand:

        assert self._source is not None,      'Developer error: The link source is not set'
        assert self._destination is not None, 'Developer error: The link destination is not set'

        linkType: LinkType = UI_ACTION_TO_LINK_TYPE[self._currentAction]

        command: CreateLinkCommand = CreateLinkCommand(
            umlFrame=self._source.umlFrame,                     # kind of a cheat
            partialName=f'Create {linkType.name.capitalize()}-Link',
            sourceShape=self._source,
            destinationShape=self._destination,
            linkType=linkType,
            umlPubSubEngine=self._umlPubSubEngine
        )
        return command
