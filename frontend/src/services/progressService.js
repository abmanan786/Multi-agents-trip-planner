import { API_BASE_URL } from './api';

/** Every event name that the backend sends. */
const EVENT_TYPES = [
  'plan_started', 'agent_started', 'agent_progress', 'agent_completed',
  'optimization_started', 'optimization_round', 'plan_completed', 'plan_failed',
];

/**
 * Opens the Server-Sent Events stream of a plan. Returns a function that closes it.
 * After an error the stream is closed for good and onError is called once: the caller
 * then switches to polling, so both methods never run together.
 */
export function openProgressStream(planId, { onEvent, onError }) {
  const source = new EventSource(`${API_BASE_URL}/api/plans/${encodeURIComponent(planId)}/events`);
  const close = () => source.close();

  const handle = (message) => {
    let event;
    try {
      event = JSON.parse(message.data);
    } catch {
      return; // one damaged message must not stop the stream
    }
    if (event.event_type === 'plan_completed' || event.event_type === 'plan_failed') close();
    onEvent(event);
  };

  EVENT_TYPES.forEach((type) => source.addEventListener(type, handle));
  source.onerror = () => {
    close();
    onError();
  };
  return close;
}
