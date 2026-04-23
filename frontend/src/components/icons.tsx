import {
  Alert02Icon,
  ArrowExpand01Icon,
  ArrowRight01Icon,
  Brain02Icon,
  Calendar01Icon,
  Cancel01Icon,
  CancelCircleIcon,
  CheckmarkCircle02Icon,
  Clock01Icon,
  Delete02Icon,
  Edit02Icon,
  FlashIcon,
  HourglassIcon,
  InboxIcon,
  InformationCircleIcon,
  Link01Icon,
  Mail01Icon,
  Message01Icon,
  PinIcon,
  PlayIcon,
  PlusSignIcon,
  Search01Icon,
  Settings02Icon,
  SparklesIcon,
  Task01Icon,
  Tick02Icon,
  UnavailableIcon,
  Undo02Icon,
  UserIcon,
  WorkflowCircle01Icon,
  ZapIcon,
} from "@hugeicons/core-free-icons";
import { HugeiconsIcon, type HugeiconsIconProps } from "@hugeicons/react";

export type IconProps = Omit<HugeiconsIconProps, "icon" | "strokeWidth">;

function makeIcon(icon: HugeiconsIconProps["icon"]) {
  return function Icon(props: IconProps) {
    return <HugeiconsIcon icon={icon} strokeWidth={2} {...props} />;
  };
}

export const TaskIcon = makeIcon(Task01Icon);
export const InboxNavIcon = makeIcon(InboxIcon);
export const MailIcon = makeIcon(Mail01Icon);
export const BoltIcon = makeIcon(FlashIcon);
export const ZapChargeIcon = makeIcon(ZapIcon);
export const BrainIcon = makeIcon(Brain02Icon);
export const SkillIcon = makeIcon(SparklesIcon);
export const ChatIcon = makeIcon(Message01Icon);
export const SettingsIcon = makeIcon(Settings02Icon);

export const ClockIcon = makeIcon(Clock01Icon);
export const CalendarIcon = makeIcon(Calendar01Icon);
export const HourglassRunningIcon = makeIcon(HourglassIcon);
export const PlayGlyphIcon = makeIcon(PlayIcon);
export const CheckIcon = makeIcon(Tick02Icon);
export const CloseIcon = makeIcon(Cancel01Icon);
export const CheckCircleIcon = makeIcon(CheckmarkCircle02Icon);
export const CancelCircleGlyphIcon = makeIcon(CancelCircleIcon);
export const AlertGlyphIcon = makeIcon(Alert02Icon);
export const InfoIcon = makeIcon(InformationCircleIcon);
export const BlockedIcon = makeIcon(UnavailableIcon);
export const UndoIcon = makeIcon(Undo02Icon);
export const DeleteIcon = makeIcon(Delete02Icon);
export const EditIcon = makeIcon(Edit02Icon);
export const PinGlyphIcon = makeIcon(PinIcon);
export const SearchIcon = makeIcon(Search01Icon);
export const PlusIcon = makeIcon(PlusSignIcon);
export const ChevronRightIcon = makeIcon(ArrowRight01Icon);
export const ExpandIcon = makeIcon(ArrowExpand01Icon);
export const LinkIcon = makeIcon(Link01Icon);
export const UserGlyphIcon = makeIcon(UserIcon);
export const WorkflowIcon = makeIcon(WorkflowCircle01Icon);
