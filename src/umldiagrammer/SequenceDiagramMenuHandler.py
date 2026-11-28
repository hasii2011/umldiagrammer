from dataclasses import dataclass
from logging import Logger
from logging import getLogger
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from wx import ClientDC
from wx import CommandEvent
from wx import EVT_CHAR
from wx import EVT_MENU
from wx import EVT_RIGHT_UP
from wx import ID_OK
from wx import KeyEvent
from wx import Menu
from wx import MenuItem
from wx import MouseEvent
from wx import NewIdRef as wxNewIdRef
from wx import Point
from wx import WXK_ESCAPE
from wx.lib.ogl import Shape

from umlmodel.SDMessage import SDMessage

from umlshapes.dialogs.DlgEditCombinedFragment import DlgEditCombinedFragment
from umlshapes.dialogs.DlgEditInstanceName import DlgEditInstanceName
from umlshapes.dialogs.DlgEditSDMessage import DlgEditSDMessage
from umlshapes.dialogs.DlgEditSDMessage import Message
from umlshapes.dialogs.DlgEditSDMessage import MessageList
from umlshapes.frames.SequenceDiagramFrame import SequenceDiagramFrame
from umlshapes.preferences.UmlPreferences import UmlPreferences
from umlshapes.sd.SDMessageType import SDMessageType
from umlshapes.sd.UmlInstanceName import UmlInstanceName
from umlshapes.sd.UmlSDCombinedFragment import UmlSDCombinedFragment
from umlshapes.sd.UmlSDInstance import UmlSDInstance
from umlshapes.sd.UmlSDLifeLine import UmlSDLifeLine
from umlshapes.sd.UmlSDMessage import UmlSDMessage
from umlshapes.sd.UmlSDMessageLabel import UmlSDMessageLabel
from umlshapes.shapes.UmlText import UmlText

from umldiagrammer.ActionMap import ActionMap
from umldiagrammer.UIAction import UIAction
from umldiagrammer.UIIdentifiers import UIIdentifiers
from umldiagrammer.actionsupervisor.ActionSupervisor import ActionSupervisor


@dataclass(frozen=True)
class SDMenuOption:
    wxId:      int
    action:    UIAction
    menuLabel: str
    helpText:  str
    shortName: str


SD_MESSAGE_OPTIONS: List[SDMenuOption] = [
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_MSG_SYNCHRONOUS,
        action=UIAction.NEW_SD_MSG_SYNCHRONOUS,
        menuLabel='Synchronous Message',
        helpText='Create synchronous messages (solid arrowhead)',
        shortName='Synchronous Message'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_MSG_ASYNCHRONOUS,
        action=UIAction.NEW_SD_MSG_ASYNCHRONOUS,
        menuLabel='Asynchronous Message',
        helpText='Create asynchronous messages (open stick arrowhead)',
        shortName='Asynchronous Message'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_MSG_RETURN,
        action=UIAction.NEW_SD_MSG_RETURN,
        menuLabel='Return Message',
        helpText='Create return messages (dashed line, open stick arrowhead)',
        shortName='Return Message'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_MSG_LOST,
        action=UIAction.NEW_SD_MSG_LOST,
        menuLabel='Lost Message',
        helpText='Create lost messages (solid line, black circle destination)',
        shortName='Lost Message'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_MSG_FOUND,
        action=UIAction.NEW_SD_MSG_FOUND,
        menuLabel='Found Message',
        helpText='Create found messages (black circle origin, arrowhead destination)',
        shortName='Found Message'
    ),
]

SD_FRAGMENT_OPTIONS: List[SDMenuOption] = [
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_FRAGMENT_LOOP,
        action=UIAction.NEW_SD_FRAGMENT_LOOP,
        menuLabel='Loop Fragment (loop)',
        helpText='Create loop combined fragment',
        shortName='Loop Fragment (loop)'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_FRAGMENT_ALT,
        action=UIAction.NEW_SD_FRAGMENT_ALT,
        menuLabel='If / Else Fragment (alt)',
        helpText='Create alt (if / else) combined fragment',
        shortName='If / Else Fragment (alt)'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_FRAGMENT_OPT,
        action=UIAction.NEW_SD_FRAGMENT_OPT,
        menuLabel='Optional Fragment (opt)',
        helpText='Create opt (optional) combined fragment',
        shortName='Optional Fragment (opt)'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_FRAGMENT_PAR,
        action=UIAction.NEW_SD_FRAGMENT_PAR,
        menuLabel='Parallel Fragment (par)',
        helpText='Create par (parallel) combined fragment',
        shortName='Parallel Fragment (par)'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_FRAGMENT_BREAK,
        action=UIAction.NEW_SD_FRAGMENT_BREAK,
        menuLabel='Break Fragment (break)',
        helpText='Create break combined fragment',
        shortName='Break Fragment (break)'
    ),
    SDMenuOption(
        wxId=UIIdentifiers.ID_SD_FRAGMENT_CRITICAL,
        action=UIAction.NEW_SD_FRAGMENT_CRITICAL,
        menuLabel='Critical Fragment (critical)',
        helpText='Create critical region combined fragment',
        shortName='Critical Fragment (critical)'
    ),
]

ALL_SD_MENU_OPTIONS: List[SDMenuOption] = SD_MESSAGE_OPTIONS + SD_FRAGMENT_OPTIONS

SD_DROPDOWN_TOOL_IDS: List[int] = [option.wxId for option in ALL_SD_MENU_OPTIONS]

SD_ACTION_SHORT_NAMES: Dict[UIAction, str] = {
    option.action: option.shortName for option in ALL_SD_MENU_OPTIONS
}


def buildSDDropDownMenu(checkedAction: UIAction) -> Menu:
    """
    Build the Sequence Diagram split-button dropdown menu containing all
    message types and combined fragment operators, checking the active option.
    """
    menu: Menu = Menu()
    appendSDCreationOptions(menu=menu, checkedAction=checkedAction)
    return menu


def appendSDCreationOptions(menu: Menu, checkedAction: UIAction):
    """
    Append the 5 message type check items, a separator, and the 6 combined
    fragment check items to the given wx.Menu.
    """
    for msgOption in SD_MESSAGE_OPTIONS:
        msgItem: MenuItem = menu.AppendCheckItem(
            id=msgOption.wxId,
            item=msgOption.menuLabel,
            help=msgOption.helpText
        )
        if msgOption.action == checkedAction:
            msgItem.Check(True)

    menu.AppendSeparator()

    for fragOption in SD_FRAGMENT_OPTIONS:
        fragItem: MenuItem = menu.AppendCheckItem(
            id=fragOption.wxId,
            item=fragOption.menuLabel,
            help=fragOption.helpText
        )
        if fragOption.action == checkedAction:
            fragItem.Check(True)


def formatSDToolTooltip(action: UIAction) -> str:
    """
    Compute descriptive tooltip text for the toolbar SD split-button reflecting
    whichever SD message or combined fragment mode is currently selected.
    """
    shortName: str = SD_ACTION_SHORT_NAMES.get(action, 'Synchronous Message')
    return f'Sequence Diagram: {shortName} (click chevron to switch)'


class SequenceDiagramMenuHandler:
    """
    Manages the right-click context menu and Escape-key cancellation for a
    SequenceDiagramFrame, providing quick switching between all SD message
    and combined fragment creation modes as well as context-sensitive editing
    of clicked messages, combined fragments, and participant instances.
    """

    def __init__(self, sequenceDiagramFrame: SequenceDiagramFrame, actionSupervisor: ActionSupervisor):
        self.logger:                Logger               = getLogger(__name__)
        self._sequenceDiagramFrame: SequenceDiagramFrame = sequenceDiagramFrame
        self._actionSupervisor:     ActionSupervisor     = actionSupervisor
        self._preferences:          UmlPreferences       = UmlPreferences()

        self._editMessageId:       int = int(wxNewIdRef())
        self._editFragmentId:      int = int(wxNewIdRef())
        self._renameInstanceId:    int = int(wxNewIdRef())
        self._changeToSyncId:      int = int(wxNewIdRef())
        self._changeToAsyncId:     int = int(wxNewIdRef())
        self._changeToReturnId:    int = int(wxNewIdRef())

        self._contextMessage:  Optional[UmlSDMessage]          = None
        self._contextFragment: Optional[UmlSDCombinedFragment] = None
        self._contextInstance: Optional[UmlSDInstance]         = None

        self._sequenceDiagramFrame.Bind(EVT_RIGHT_UP, self._onRightUp)
        self._sequenceDiagramFrame.Bind(EVT_CHAR, self._onChar)

    def _onChar(self, event: KeyEvent):
        keyCode: int = event.GetKeyCode()
        if keyCode == WXK_ESCAPE:
            if self._actionSupervisor.currentAction != UIAction.SELECTOR:
                self._actionSupervisor.cancelCurrentAction()
                return
        event.Skip()

    def _onRightUp(self, event: MouseEvent):
        clickPoint:      Point = event.GetPosition()
        unscrolledPoint: Point = self._sequenceDiagramFrame.CalcUnscrolledPosition(clickPoint)

        hitShape: Optional[Shape]
        hitShape, _attachment = self._sequenceDiagramFrame.FindShape(unscrolledPoint.x, unscrolledPoint.y)

        if isinstance(hitShape, UmlText):
            event.Skip()
            return

        self._resolveContextTargets(hitShape=hitShape)

        menu: Menu = self._buildContextMenu()
        self._sequenceDiagramFrame.PopupMenu(menu, clickPoint)
        menu.Destroy()

        self._clearContextTargets()

    def _resolveContextTargets(self, hitShape: Optional[Shape]):
        self._clearContextTargets()
        if hitShape is None:
            return

        if isinstance(hitShape, UmlSDMessage):
            self._contextMessage = hitShape
        elif isinstance(hitShape, UmlSDMessageLabel):
            parentShape: Optional[Shape] = hitShape.parent
            if isinstance(parentShape, UmlSDMessage):
                self._contextMessage = parentShape
        elif isinstance(hitShape, UmlSDCombinedFragment):
            self._contextFragment = hitShape
        elif isinstance(hitShape, UmlSDInstance):
            self._contextInstance = hitShape
        elif isinstance(hitShape, UmlInstanceName):
            instanceParent: Optional[Shape] = hitShape.GetParent()
            if isinstance(instanceParent, UmlSDInstance):
                self._contextInstance = instanceParent
        elif isinstance(hitShape, UmlSDLifeLine):
            self._contextInstance = hitShape.umlSDInstance

    def _clearContextTargets(self):
        self._contextMessage = None
        self._contextFragment = None
        self._contextInstance = None

    def _buildContextMenu(self) -> Menu:
        menu:          Menu     = Menu()
        currentAction: UIAction = self._actionSupervisor.currentAction

        if self._contextMessage is not None:
            self._appendMessageEditItems(menu=menu, targetMessage=self._contextMessage)
            menu.AppendSeparator()
        elif self._contextInstance is not None:
            menu.Append(self._renameInstanceId, 'Rename Instance...', 'Rename this participant instance')
            menu.Bind(EVT_MENU, self._onRenameInstance, id=self._renameInstanceId)
            menu.AppendSeparator()
        elif self._contextFragment is not None:
            menu.Append(self._editFragmentId, 'Edit Combined Fragment...', 'Edit fragment operator and guards')
            menu.Bind(EVT_MENU, self._onEditCombinedFragment, id=self._editFragmentId)
            menu.AppendSeparator()

        appendSDCreationOptions(menu=menu, checkedAction=currentAction)

        menu.AppendSeparator()
        instanceItem: MenuItem = menu.AppendCheckItem(
            id=UIIdentifiers.ID_SD_INSTANCE,
            item='New Participant Instance',
            help='Create a new sequence diagram participant instance'
        )
        if currentAction == UIAction.NEW_SD_INSTANCE:
            instanceItem.Check(True)

        selectorItem: MenuItem = menu.AppendCheckItem(
            id=UIIdentifiers.ID_ARROW,
            item='Selection Tool (Esc)',
            help='Return to the selection arrow tool'
        )
        if currentAction == UIAction.SELECTOR:
            selectorItem.Check(True)

        for sdOption in ALL_SD_MENU_OPTIONS:
            menu.Bind(EVT_MENU, self._onCreationModeSelected, id=sdOption.wxId)
        menu.Bind(EVT_MENU, self._onCreationModeSelected, id=UIIdentifiers.ID_SD_INSTANCE)
        menu.Bind(EVT_MENU, self._onCreationModeSelected, id=UIIdentifiers.ID_ARROW)

        return menu

    def _appendMessageEditItems(self, menu: Menu, targetMessage: UmlSDMessage):
        menu.Append(self._editMessageId, 'Edit Message...', 'Edit message text')
        menu.Bind(EVT_MENU, self._onEditMessage, id=self._editMessageId)

        if targetMessage.isLostMessage is False and targetMessage.isFoundMessage is False:
            typeSubMenu: Menu = Menu()

            syncItem: MenuItem = typeSubMenu.AppendCheckItem(
                id=self._changeToSyncId,
                item='Synchronous',
                help='Solid line with filled arrowhead'
            )
            if targetMessage.messageType == SDMessageType.SYNCHRONOUS:
                syncItem.Check(True)

            asyncItem: MenuItem = typeSubMenu.AppendCheckItem(
                id=self._changeToAsyncId,
                item='Asynchronous',
                help='Solid line with open stick arrowhead'
            )
            if targetMessage.messageType == SDMessageType.ASYNCHRONOUS:
                asyncItem.Check(True)

            typeSubMenu.Bind(EVT_MENU, self._onChangeMessageType, id=self._changeToSyncId)
            typeSubMenu.Bind(EVT_MENU, self._onChangeMessageType, id=self._changeToAsyncId)

            if targetMessage.isReflexiveMessage is False:
                returnItem: MenuItem = typeSubMenu.AppendCheckItem(
                    id=self._changeToReturnId,
                    item='Return',
                    help='Dashed line with open stick arrowhead'
                )
                if targetMessage.messageType == SDMessageType.RETURN:
                    returnItem.Check(True)
                typeSubMenu.Bind(EVT_MENU, self._onChangeMessageType, id=self._changeToReturnId)

            menu.AppendSubMenu(typeSubMenu, 'Change Message Type')

    def _onCreationModeSelected(self, event: CommandEvent):
        eventId:        int      = event.GetId()
        selectedAction: UIAction = ActionMap[eventId]
        self._actionSupervisor.currentAction = selectedAction

    def _onEditMessage(self, _event: CommandEvent):
        if self._contextMessage is None:
            return

        targetMessage: UmlSDMessage = self._contextMessage
        modelMessage:  SDMessage    = targetMessage.sdMessage
        messageChoices: MessageList = self._collectExistingMessages()

        if self._sequenceDiagramFrame.HasCapture():
            self._sequenceDiagramFrame.ReleaseMouse()

        try:
            with DlgEditSDMessage(
                parent=self._sequenceDiagramFrame,
                sdMessage=modelMessage,
                messages=messageChoices
            ) as dlg:
                if dlg.ShowModal() == ID_OK:
                    targetMessage.sdMessage = dlg.sdMessage
                    dc: ClientDC = ClientDC(self._sequenceDiagramFrame)
                    self._sequenceDiagramFrame.PrepareDC(dc)
                    targetMessage.updateMessageLabelPosition(dc=dc)
                    self._sequenceDiagramFrame.frameModified = True
                    self._sequenceDiagramFrame.refresh()
        finally:
            if self._sequenceDiagramFrame.HasCapture():
                self._sequenceDiagramFrame.ReleaseMouse()

    def _onChangeMessageType(self, event: CommandEvent):
        if self._contextMessage is None:
            return

        targetMessage: UmlSDMessage = self._contextMessage
        eventId:       int          = event.GetId()
        newType:       SDMessageType

        if eventId == self._changeToSyncId:
            newType = SDMessageType.SYNCHRONOUS
        elif eventId == self._changeToAsyncId:
            newType = SDMessageType.ASYNCHRONOUS
        elif eventId == self._changeToReturnId:
            newType = SDMessageType.RETURN
        else:
            return

        if targetMessage.messageType != newType:
            targetMessage.messageType = newType
            self._sequenceDiagramFrame.frameModified = True
            self._sequenceDiagramFrame.refresh()

    def _onEditCombinedFragment(self, _event: CommandEvent):
        if self._contextFragment is None:
            return

        targetFragment: UmlSDCombinedFragment = self._contextFragment
        if self._sequenceDiagramFrame.HasCapture():
            self._sequenceDiagramFrame.ReleaseMouse()

        try:
            with DlgEditCombinedFragment(
                parent=self._sequenceDiagramFrame,
                operator=targetFragment.operator,
                operands=targetFragment.operands
            ) as dlg:
                if dlg.ShowModal() == ID_OK:
                    targetFragment.operator = dlg.operator
                    targetFragment.operands = dlg.operands
                    self._sequenceDiagramFrame.frameModified = True
                    self._sequenceDiagramFrame.refresh()
        finally:
            if self._sequenceDiagramFrame.HasCapture():
                self._sequenceDiagramFrame.ReleaseMouse()

    def _onRenameInstance(self, _event: CommandEvent):
        if self._contextInstance is None:
            return

        targetInstance: UmlSDInstance   = self._contextInstance
        instanceHeader: UmlInstanceName = cast(UmlInstanceName, targetInstance.instanceName)
        if self._sequenceDiagramFrame.HasCapture():
            self._sequenceDiagramFrame.ReleaseMouse()

        try:
            with DlgEditInstanceName(
                parent=self._sequenceDiagramFrame,
                instanceName=instanceHeader.instanceName
            ) as dlg:
                if dlg.ShowModal() == ID_OK:
                    instanceHeader.instanceName = dlg.instanceName
                    if self._preferences.autoFitInstanceWidth:
                        targetInstance.reFitWidth()
                    self._sequenceDiagramFrame.frameModified = True
                    self._sequenceDiagramFrame.refresh()
        finally:
            if self._sequenceDiagramFrame.HasCapture():
                self._sequenceDiagramFrame.ReleaseMouse()

    def _collectExistingMessages(self) -> MessageList:
        seenLabels: List[Message] = []
        for diagramShape in self._sequenceDiagramFrame.umlShapes:
            if isinstance(diagramShape, UmlSDMessage):
                labelText: str = diagramShape.sdMessage.message
                if labelText != '':
                    msgEntry: Message = Message(labelText)
                    if msgEntry not in seenLabels:
                        seenLabels.append(msgEntry)
        return MessageList(seenLabels)
