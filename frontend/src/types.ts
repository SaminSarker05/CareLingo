export interface ScheduleEntry { day: string; time: string }
export interface Segment { lang: string; text: string }
export type PartName = 'dosage' | 'instructions';
export interface Part { text: string | null; source: 'builtin' | 'yours' | 'google' | 'missing' }
export interface Message {
  english: string;
  segments: Segment[];
  parts: Partial<Record<PartName, Part>>;
  complete: boolean;
}

export interface Prescription {
  _id: string;
  recipient_id: string;
  medication: string;
  dosage: string;
  instructions: string;
  dosage_translated: string;
  instructions_translated: string;
  schedule: ScheduleEntry[];
  status: 'active' | 'paused' | 'done';
  message: Message;
}

export type DayState = 'empty' | 'upcoming' | 'answered' | 'placed' | 'missed' | 'norecord';
export interface WeekDay { day: string; date: string; state: DayState; today: boolean }
export interface NextDose { at: string; time: string; day: string; in_days: number; medication: string }

export interface PersonFields { name: string; phone: string; language: string; timezone: string }
export interface Recipient extends PersonFields {
  _id: string;
  color: number;
  prescriptions: Prescription[];
  next_dose: NextDose | null;
  week: WeekDay[];
}

export type CallStatus = 'placing' | 'waiting' | 'ringing' | 'answered' | 'placed' | 'missed' | 'failed';
export interface Call {
  _id: string;
  prescription_id: string;
  kind: 'scheduled' | 'test';
  timestamp: string;
  date: string;
  scheduled_time: string;
  medication: string;
  message: Message;
  status: CallStatus;
}
export interface RingingCall extends Call {
  recipient: { _id: string; name: string; phone: string; language: string; color: number };
}

export interface Settings { calls: 'simulated' | 'twilio'; invite_only: boolean }

export const DAYS_OF_WEEK = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

export const TIMEZONES = [
  { label: 'New York (Eastern)', value: 'America/New_York' },
  { label: 'Chicago (Central)', value: 'America/Chicago' },
  { label: 'Denver (Mountain)', value: 'America/Denver' },
  { label: 'Los Angeles (Pacific)', value: 'America/Los_Angeles' },
  { label: 'Mexico City', value: 'America/Mexico_City' },
  { label: 'Bogotá', value: 'America/Bogota' },
  { label: 'São Paulo', value: 'America/Sao_Paulo' },
  { label: 'London', value: 'Europe/London' },
  { label: 'Paris, Berlin, Madrid', value: 'Europe/Paris' },
  { label: 'Cairo', value: 'Africa/Cairo' },
  { label: 'Dubai', value: 'Asia/Dubai' },
  { label: 'India', value: 'Asia/Kolkata' },
  { label: 'Dhaka', value: 'Asia/Dhaka' },
  { label: 'Ho Chi Minh City', value: 'Asia/Ho_Chi_Minh' },
  { label: 'Beijing, Shanghai', value: 'Asia/Shanghai' },
  { label: 'Hong Kong', value: 'Asia/Hong_Kong' },
  { label: 'Seoul', value: 'Asia/Seoul' },
  { label: 'Tokyo', value: 'Asia/Tokyo' },
  { label: 'UTC', value: 'UTC' },
];
