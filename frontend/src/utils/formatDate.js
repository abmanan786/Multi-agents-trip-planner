/* Trip dates ("2027-01-10") and trip times ("2027-01-10T08:00:00") have no time zone.
   They are read and shown as UTC, so no browser can move them to another day. */
const asUtc = (value) => new Date(value.length === 10 ? `${value}T00:00:00Z` : `${value}Z`);

const show = (date, options) => new Intl.DateTimeFormat('en-GB', options).format(date);

/** Sun, 10 Jan 2027 */
export const formatDate = (value) =>
  show(asUtc(value), { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });

/** 10 Jan */
export const formatShortDate = (value) => show(asUtc(value), { day: 'numeric', month: 'short', timeZone: 'UTC' });

/** Sun, 10 Jan, 08:00 */
export const formatTripTime = (value) =>
  show(asUtc(value), { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'UTC' });

/** Real moments such as "created at" do have a time zone and use the visitor's local time. */
export const formatTimestamp = (value) =>
  show(new Date(value), { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });

/** Today in Pakistan as "YYYY-MM-DD". The backend compares dates in the same time zone. */
export const todayInPakistan = () =>
  new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Karachi', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
