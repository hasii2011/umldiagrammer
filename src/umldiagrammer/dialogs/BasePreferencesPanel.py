
from typing import TYPE_CHECKING
from abc import ABC
from abc import ABCMeta
from abc import abstractmethod

from wx import BORDER_DEFAULT

from wx import Window

from wx.lib.sized_controls import SizedPanel

from umldiagrammer.preferences.DiagrammerPreferences import DiagrammerPreferences

if TYPE_CHECKING:
    from wx.siplib import wrappertype
else:
    # noinspection SpellCheckingInspection
    wrappertype = type(Window)


class WxABCMeta(ABCMeta, wrappertype):
    """
    Combined metaclass for abstract wxPython widget subclasses.

    Resolves the metaclass conflict between abc.ABCMeta and wxPython's
    SIP wrappertype metaclass.
    """
    pass


class BasePreferencesPanel(SizedPanel, ABC, metaclass=WxABCMeta):

    def __init__(self, parent: Window, style: int = BORDER_DEFAULT):

        super().__init__(parent, style=style)

        self._preferences: DiagrammerPreferences = DiagrammerPreferences()

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def _setControlValues(self):
        pass

    def _fixPanelSize(self, panel: SizedPanel):
        """
        Use this method or a dialog will not get resized correctly
        A little trick to make sure that the sizer cannot be resized to
        less screen space than the controls needs;

        Args:
            panel:
        """
        panel.Fit()
        panel.SetMinSize(panel.GetSize())
