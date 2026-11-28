from enum import Enum


class UIAction(Enum):

    SELECTOR             = 'Selector'
    NEW_CLASS            = 'NewClass'
    NEW_ACTOR            = 'NewActor'
    NEW_USECASE          = 'NewUseCase'
    NEW_NOTE             = 'NewNote'
    NEW_IMPLEMENT_LINK   = 'NewImplementLink'
    NEW_INTERFACE        = 'NewInterface'
    NEW_AGGREGATION_LINK = 'NewAggregationLink',
    NEW_COMPOSITION_LINK = 'NewCompositionLink'
    NEW_ASSOCIATION_LINK = 'NewAssociationLink'
    NEW_NOTE_LINK        = 'NewNoteLink'
    NEW_TEXT             = 'NewText'

    NEW_INHERIT_LINK         = 'NewInheritLink'
    DESTINATION_INHERIT_LINK = 'DestinationInheritLink'

    DESTINATION_IMPLEMENT_LINK   = 'DestinationImplementLink'
    DESTINATION_AGGREGATION_LINK = 'DestinationAggregationLink'
    DESTINATION_COMPOSITION_LINK = 'DestinationCompositionLink'
    DESTINATION_ASSOCIATION_LINK = 'DestinationAssociationLink'
    DESTINATION_NOTE_LINK        = 'DestinationNoteLink'

    NEW_SD_INSTANCE          = 'NewSDInstance'
    NEW_SD_MESSAGE           = 'NewSDMessage'
    NEW_SD_MSG_SYNCHRONOUS   = 'NewSDMsgSynchronous'
    NEW_SD_MSG_ASYNCHRONOUS  = 'NewSDMsgAsynchronous'
    NEW_SD_MSG_RETURN        = 'NewSDMsgReturn'
    NEW_SD_MSG_LOST          = 'NewSDMsgLost'
    NEW_SD_MSG_FOUND         = 'NewSDMsgFound'
    NEW_SD_FRAGMENT_LOOP     = 'NewSDFragmentLoop'
    NEW_SD_FRAGMENT_ALT      = 'NewSDFragmentAlt'
    NEW_SD_FRAGMENT_OPT      = 'NewSDFragmentOpt'
    NEW_SD_FRAGMENT_PAR      = 'NewSDFragmentPar'
    NEW_SD_FRAGMENT_BREAK    = 'NewSDFragmentBreak'
    NEW_SD_FRAGMENT_CRITICAL = 'NewSDFragmentCritical'
    DESTINATION_SD_MESSAGE   = 'DestinationSDMessage'
    NO_ACTION                = 'NoAction'

    def __str__(self) -> str:
        return str(self.name)

    def __repr__(self) -> str:
        return self.name
