// Generated from track/event_dictionary.yaml — do not edit by hand.
// SDK compile-time validation of event names and property shapes.

export type TrackingEventName =
  | 'app_launch'
  | 'page_view'
  | 'auth_success'
  | 'auth_apply'
  | 'resource_view'
  | 'resource_publish'
  | 'connect_request'
  | 'event_view'
  | 'event_register'
  | 'event_checkin'
  | 'faq_ask'
  | 'faq_feedback'
  | 'share';

export interface TrackingEventPropsBase {
  [key: string]: unknown;
}

export interface TrackingAppLaunchProps extends TrackingEventPropsBase {
  launch_source?: string;
}

export interface TrackingPageViewProps extends TrackingEventPropsBase {
  page: string;
  from?: string;
}

export interface TrackingAuthSuccessProps extends TrackingEventPropsBase {
}

export interface TrackingAuthApplyProps extends TrackingEventPropsBase {
  apply_channel?: string;
}

export interface TrackingResourceViewProps extends TrackingEventPropsBase {
  item_id: string;
  from?: string;
}

export interface TrackingResourcePublishProps extends TrackingEventPropsBase {
  item_id: string;
  kind: string;
}

export interface TrackingConnectRequestProps extends TrackingEventPropsBase {
  item_id: string;
}

export interface TrackingEventViewProps extends TrackingEventPropsBase {
  event_id: string;
}

export interface TrackingEventRegisterProps extends TrackingEventPropsBase {
  event_id: string;
  signup_state: string;
}

export interface TrackingEventCheckinProps extends TrackingEventPropsBase {
  event_id: string;
  method: string;
}

export interface TrackingFaqAskProps extends TrackingEventPropsBase {
  question_len: number;
  hit_faq: boolean;
}

export interface TrackingFaqFeedbackProps extends TrackingEventPropsBase {
  answer_id: string;
  useful: boolean;
}

export interface TrackingShareProps extends TrackingEventPropsBase {
  page: string;
  target_type: string;
  target_id?: string;
}

export interface TrackingEventMap {
  'app_launch': TrackingAppLaunchProps;
  'page_view': TrackingPageViewProps;
  'auth_success': TrackingAuthSuccessProps;
  'auth_apply': TrackingAuthApplyProps;
  'resource_view': TrackingResourceViewProps;
  'resource_publish': TrackingResourcePublishProps;
  'connect_request': TrackingConnectRequestProps;
  'event_view': TrackingEventViewProps;
  'event_register': TrackingEventRegisterProps;
  'event_checkin': TrackingEventCheckinProps;
  'faq_ask': TrackingFaqAskProps;
  'faq_feedback': TrackingFaqFeedbackProps;
  'share': TrackingShareProps;
}

export type TrackingEvent<K extends TrackingEventName = TrackingEventName> = {
  name: K;
  props: TrackingEventMap[K];
};
