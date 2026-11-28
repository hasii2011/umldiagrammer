
from typing import Any
from typing import List
from typing import cast
from typing import Optional

from types import SimpleNamespace

from unittest import TestSuite
from unittest import defaultTestLoader
from unittest import main as unitTestMain
from unittest.mock import patch

from wx.lib.ogl import OGLInitialize
from wx.lib.ogl import Shape

from wx import App
from wx import Bitmap
from wx import Frame
from wx import GetApp
from wx import MemoryDC
from wx import Menu

from codeallybasic.SingletonV3 import SingletonV3
from codeallybasic.UnitTestBase import UnitTestBase

from umlmodel.SDInstance import SDInstance

from umlshapes.commands.CommandCreateSDCombinedFragment import CommandCreateSDCombinedFragment
from umlshapes.frames.SequenceDiagramFrame import SequenceDiagramFrame
from umlshapes.pubsubengine.UmlPubSubEngine import UmlPubSubEngine
from umlshapes.sd.SDFragmentOperator import SDFragmentOperator
from umlshapes.sd.SDMessageCreationHandler import SDMessageCreationHandler
from umlshapes.sd.SDMessageType import SDMessageType
from umlshapes.sd.UmlSDCombinedFragment import UmlSDCombinedFragment
from umlshapes.sd.UmlSDInstance import UmlSDInstance
from umlshapes.sd.UmlSDLifeLine import UmlSDLifeLine
from umlshapes.types.UmlPosition import UmlPosition

from umldiagrammer.ActionMap import ActionMap
from umldiagrammer.DiagrammerTypes import ACTION_SUPERVISOR_ID
from umldiagrammer.DiagrammerTypes import APPLICATION_FRAME_ID
from umldiagrammer.SequenceDiagramMenuHandler import ALL_SD_MENU_OPTIONS
from umldiagrammer.SequenceDiagramMenuHandler import buildSDDropDownMenu
from umldiagrammer.SequenceDiagramMenuHandler import formatSDToolTooltip
from umldiagrammer.UIAction import UIAction
from umldiagrammer.UIIdentifiers import UIIdentifiers
from umldiagrammer.actionsupervisor.ActionSupervisor import ActionSupervisor
from umldiagrammer.pubsubengine.AppPubSubEngine import AppPubSubEngine
from umldiagrammer.pubsubengine.MessageType import MessageType


_wxApp: Optional[App] = None


class TestSequenceDiagramActions(UnitTestBase):
    """
    Unit tests covering Sequence Diagram sticky message/fragment modes,
    dropdown menu construction, and CommandCreateSDCombinedFragment behavior.
    """

    @classmethod
    def setUpClass(cls):
        global _wxApp
        super().setUpClass()
        existingApp: Optional[App] = cast(Optional[App], GetApp())
        if existingApp is None:
            _wxApp = App(False)
        OGLInitialize()

    def setUp(self):
        super().setUp()
        SingletonV3._instances.pop(ActionSupervisor, None)

        self._topFrame: Frame             = Frame(None)
        self._appPubSub: AppPubSubEngine  = AppPubSubEngine()
        self._umlPubSub: UmlPubSubEngine  = UmlPubSubEngine()
        self._selectedTools: List[int]    = []
        self._statusMessages: List[str]   = []

        self._appPubSub.subscribe(
            messageType=MessageType.SELECT_TOOL,
            uniqueId=APPLICATION_FRAME_ID,
            listener=self._onSelectTool
        )
        self._appPubSub.subscribe(
            messageType=MessageType.UPDATE_APPLICATION_STATUS_MSG,
            uniqueId=APPLICATION_FRAME_ID,
            listener=self._onStatusMessage
        )

        self._supervisor: ActionSupervisor = ActionSupervisor(
            appPubSubEngine=self._appPubSub,
            umlPubSubEngine=self._umlPubSub
        )
        self._prefsPatch: Any = patch.object(
            self._supervisor,
            '_preferences',
            SimpleNamespace(stickySDCreation=True)
        )
        self._prefsPatch.start()
        self._sdFrame: SequenceDiagramFrame = SequenceDiagramFrame(
            parent=self._topFrame,
            umlPubSubEngine=self._umlPubSub
        )
        self._supervisor.registerNewFrame(frameId=self._sdFrame.id)
        self._appPubSub.sendMessage(
            messageType=MessageType.ACTIVE_DOCUMENT_CHANGED,
            uniqueId=ACTION_SUPERVISOR_ID,
            activeFrame=self._sdFrame
        )

    def tearDown(self):
        self._prefsPatch.stop()
        self._topFrame.Destroy()
        SingletonV3._instances.pop(ActionSupervisor, None)
        super().tearDown()

    def _onSelectTool(self, toolId: int):
        self._selectedTools.append(toolId)

    def _onStatusMessage(self, message: str):
        self._statusMessages.append(message)

    def testDefaultSplitButtonActivatesStickySyncMessage(self):
        self._supervisor.currentAction = ActionMap[UIIdentifiers.ID_SD_MESSAGE]

        self.assertEqual(UIAction.NEW_SD_MSG_SYNCHRONOUS, self._supervisor.currentAction)
        self.assertEqual(UIAction.NEW_SD_MSG_SYNCHRONOUS, self._supervisor.activeSDAction)
        self.assertEqual(UIIdentifiers.ID_SD_MESSAGE, self._selectedTools[-1])

    def testSwitchAllMessageTypesAndRememberLastSelection(self):
        expectedPairs: List[tuple[UIAction, SDMessageType]] = [
            (UIAction.NEW_SD_MSG_SYNCHRONOUS,  SDMessageType.SYNCHRONOUS),
            (UIAction.NEW_SD_MSG_ASYNCHRONOUS, SDMessageType.ASYNCHRONOUS),
            (UIAction.NEW_SD_MSG_RETURN,       SDMessageType.RETURN),
            (UIAction.NEW_SD_MSG_LOST,         SDMessageType.LOST),
            (UIAction.NEW_SD_MSG_FOUND,        SDMessageType.FOUND),
        ]

        for uiAction, expectedType in expectedPairs:
            self._supervisor.currentAction = uiAction
            handler: SDMessageCreationHandler = self._supervisor._getSDMessageHandler(
                sequenceDiagramFrame=self._sdFrame
            )
            self.assertEqual(expectedType, handler.messageType)
            self.assertTrue(handler.enableMessageCreation)

            restoredPrompt: str = self._supervisor.resolveStatusMessage(message='')
            self.assertIn('Message', restoredPrompt)

            stepTwoPrompt: str = self._supervisor.resolveStatusMessage(message='Click on destination lifeline')
            self.assertTrue(stepTwoPrompt.endswith('Click on destination lifeline'))

        self._supervisor.cancelCurrentAction()
        self.assertEqual(UIAction.SELECTOR, self._supervisor.currentAction)

        self._supervisor.currentAction = UIAction.NEW_SD_MESSAGE
        self.assertEqual(UIAction.NEW_SD_MSG_FOUND, self._supervisor.currentAction)

    def testDropDownMenuChecksExactlyActiveOption(self):
        for option in ALL_SD_MENU_OPTIONS:
            menu: Menu = buildSDDropDownMenu(checkedAction=option.action)
            checkedIds: List[int] = []
            for menuItem in menu.GetMenuItems():
                if menuItem.IsCheckable() and menuItem.IsChecked():
                    checkedIds.append(menuItem.GetId())

            self.assertEqual([option.wxId], checkedIds)
            tooltipText: str = formatSDToolTooltip(action=option.action)
            self.assertIn(option.shortName, tooltipText)
            menu.Destroy()

    def testCombinedFragmentPlacementZOrderAndUndoRedo(self):
        instance: UmlSDInstance = UmlSDInstance(sdInstance=SDInstance('OrderService'))
        instance.umlFrame = self._sdFrame
        self._sdFrame.umlDiagram.AddShape(instance)
        instance.Move(MemoryDC(Bitmap(10, 10)), 200, 50)
        instance.Show(True)

        self._supervisor.currentAction = UIAction.NEW_SD_FRAGMENT_ALT

        with patch.object(
            CommandCreateSDCombinedFragment,
            '_promptForFragmentConfiguration',
            return_value=True
        ):
            self._supervisor.doAction(
                umlFrame=self._sdFrame,
                umlPosition=UmlPosition(x=200, y=140)
            )

        self.assertEqual(UIAction.NEW_SD_FRAGMENT_ALT, self._supervisor.currentAction)

        lifelineHit: Optional[Shape]
        lifelineHit, _attachment = self._sdFrame.FindShape(200, 150)
        self.assertIsInstance(lifelineHit, UmlSDLifeLine)

        fragmentHit: Optional[Shape]
        fragmentHit, _fragAttachment = self._sdFrame.FindShape(110, 150)
        self.assertIsInstance(fragmentHit, UmlSDCombinedFragment)

        placedFragment: UmlSDCombinedFragment = cast(UmlSDCombinedFragment, fragmentHit)
        self.assertEqual(SDFragmentOperator.ALT, placedFragment.operator)
        self.assertEqual(2, len(placedFragment.operands))

        self.assertTrue(self._sdFrame.commandProcessor.CanUndo())
        self._sdFrame.commandProcessor.Undo()

        afterUndoHit: Optional[Shape]
        afterUndoHit, _undoAttachment = self._sdFrame.FindShape(110, 150)
        self.assertIsNone(afterUndoHit)

        self._sdFrame.commandProcessor.Redo()
        afterRedoHit: Optional[Shape]
        afterRedoHit, _redoAttachment = self._sdFrame.FindShape(110, 150)
        self.assertIsInstance(afterRedoHit, UmlSDCombinedFragment)

    def testCombinedFragmentDialogCancelAbortsSubmission(self):
        self._supervisor.currentAction = UIAction.NEW_SD_FRAGMENT_LOOP

        with patch.object(
            CommandCreateSDCombinedFragment,
            '_promptForFragmentConfiguration',
            return_value=False
        ):
            self._supervisor.doAction(
                umlFrame=self._sdFrame,
                umlPosition=UmlPosition(x=180, y=140)
            )

        self.assertFalse(self._sdFrame.commandProcessor.CanUndo())

    def testNonStickySDMessageResetsToSelectorOnCompletion(self):
        with patch.object(self._supervisor, '_preferences', SimpleNamespace(stickySDCreation=False)):
            self._supervisor.currentAction = UIAction.NEW_SD_MSG_SYNCHRONOUS
            handler: SDMessageCreationHandler = self._supervisor._getSDMessageHandler(
                sequenceDiagramFrame=self._sdFrame
            )
            self.assertTrue(handler.enableMessageCreation)

            resolved: str = self._supervisor.resolveStatusMessage(message='')

            self.assertEqual('Ready', resolved)
            self.assertEqual(UIAction.SELECTOR, self._supervisor.currentAction)
            self.assertFalse(handler.enableMessageCreation)
            self.assertEqual(UIIdentifiers.ID_ARROW, self._selectedTools[-1])

    def testNonStickySDCombinedFragmentResetsToSelectorOnCompletion(self):
        with patch.object(self._supervisor, '_preferences', SimpleNamespace(stickySDCreation=False)):
            self._supervisor.currentAction = UIAction.NEW_SD_FRAGMENT_OPT
            with patch.object(
                CommandCreateSDCombinedFragment,
                '_promptForFragmentConfiguration',
                return_value=True
            ):
                self._supervisor.doAction(
                    umlFrame=self._sdFrame,
                    umlPosition=UmlPosition(x=180, y=140)
                )

            self.assertEqual(UIAction.SELECTOR, self._supervisor.currentAction)
            self.assertEqual(UIIdentifiers.ID_ARROW, self._selectedTools[-1])


def suite() -> TestSuite:
    testSuite: TestSuite = TestSuite()
    testSuite.addTest(defaultTestLoader.loadTestsFromTestCase(testCaseClass=TestSequenceDiagramActions))
    return testSuite


if __name__ == '__main__':
    unitTestMain()
