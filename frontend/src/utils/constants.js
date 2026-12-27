import {
  Bus, Car, CloudSun, Coffee, Compass, Landmark, Leaf, Mountain, MountainSnow, Plane, ShoppingBag, Sofa,
  TrainFront, Users, Utensils, Wallet,
} from 'lucide-react';

/* Display information only (names, icons, colors, explanations).
   Cities, interests, limits, prices and results always come from the backend. */

/** The five agents, in the order in which they work. Keys are the backend's agent names. */
export const AGENTS = {
  coordinator: {
    name: 'Coordinator Agent', icon: Compass, color: 'var(--agent-coordinator)',
    short: 'Reads your request, briefs the other agents and writes the final summary.',
    role: 'Travel planning coordinator',
    responsibilities: ['Understands the trip request', 'Gives instructions to each specialist', 'Combines all results into one plan'],
    input: 'Your trip form and rough budget shares',
    output: 'Instructions, trip title, summary and travel tips',
  },
  transport_hotel: {
    name: 'Transport & Hotel Agent', icon: Plane, color: 'var(--agent-transport)',
    short: 'Compares routes and hotels and picks one of each for your style and budget.',
    role: 'Transport and hotel specialist',
    responsibilities: ['Selects one route', 'Selects one hotel', 'Finds cheaper options when the plan is over budget'],
    input: 'Coordinator instructions, route and hotel records',
    output: 'One transport option and one hotel',
  },
  activities: {
    name: 'Activities Agent', icon: Mountain, color: 'var(--agent-activities)',
    short: 'Fills your mornings, afternoons and evenings with places you will enjoy.',
    role: 'Activities planner',
    responsibilities: ['Matches places to your interests', 'Respects opening hours and travel time', 'Never repeats a place'],
    input: 'Coordinator instructions, place records and free time slots',
    output: 'A day-by-day itinerary',
  },
  weather: {
    name: 'Weather Agent', icon: CloudSun, color: 'var(--agent-weather)',
    short: 'Explains the expected weather and prepares your packing list.',
    role: 'Weather and packing advisor',
    responsibilities: ['Summarises the estimated weather', 'Prepares the packing checklist', 'Adds weather-related tips'],
    input: 'Destination and travel dates',
    output: 'Weather summary, packing list and tips',
  },
  budget: {
    name: 'Budget Agent', icon: Wallet, color: 'var(--agent-budget)',
    short: 'Reviews the calculated cost and asks for cheaper options when needed.',
    role: 'Budget reviewer',
    responsibilities: ['Reviews costs calculated by Python', 'Compares the total with your budget', 'Requests cheaper alternatives'],
    input: 'The complete cost calculation and your budget',
    output: 'Budget decision and explanation',
  },
};

/** Friendly text for the backend's planning stages. */
export const STAGE_LABELS = {
  queued: 'Waiting to start',
  analysing_request: 'Understanding your request',
  selecting_transport_and_hotel: 'Selecting transport and hotel',
  planning_activities: 'Planning activities',
  checking_weather: 'Checking the weather',
  reviewing_budget: 'Reviewing the budget',
  optimizing_budget: 'Finding cheaper options',
  writing_summary: 'Writing the final plan',
  completed: 'Plan completed',
  failed: 'Planning stopped',
};

/** Form presets for the home page. They only fill the form; they are not results. */
export const EXAMPLE_TRIPS = [
  {
    id: 'hunza', title: 'Hunza Trip', text: 'High peaks, forts and a turquoise lake.',
    values: { from: 'Lahore', to: 'Hunza', days: 5, travelers: 2, budget: 80000, style: 'balanced', interests: ['adventure', 'nature'] },
  },
  {
    id: 'murree', title: 'Murree Trip', text: 'A short family break among pine hills.',
    values: { from: 'Islamabad', to: 'Murree', days: 3, travelers: 4, budget: 60000, style: 'balanced', interests: ['nature', 'family'] },
  },
  {
    id: 'swat', title: 'Swat Trip', text: 'A green river valley with more comfort.',
    values: { from: 'Karachi', to: 'Swat', days: 4, travelers: 2, budget: 150000, style: 'comfort', interests: ['nature', 'adventure'] },
  },
];

export const STYLE_TEXT = {
  budget: 'Affordable hotels, transport and activities.',
  balanced: 'A balance between comfort and expenses.',
  comfort: 'Higher comfort and premium available options.',
};

export const INTEREST_ICONS = {
  nature: Leaf, adventure: MountainSnow, culture: Landmark, food: Utensils, relaxation: Coffee, shopping: ShoppingBag, family: Users,
};

export const STYLE_ICONS = { budget: Wallet, balanced: Compass, comfort: Sofa };

export const TRANSPORT_ICONS = { bus: Bus, car: Car, flight: Plane, train: TrainFront };

/** The parts of result.budget that make up the total, with their chart colors. */
export const COST_PARTS = [
  { key: 'hotel_cost', label: 'Hotel', color: '#0EA5E9' },
  { key: 'transport_cost', label: 'Transport', color: '#6366F1' },
  { key: 'food_cost', label: 'Food', color: '#F59E0B' },
  { key: 'local_transport_cost', label: 'Local transport', color: '#0D9488' },
  { key: 'activities_cost', label: 'Activities', color: '#F43F5E' },
  { key: 'buffer_cost', label: 'Buffer (5%)', color: '#94A3B8' },
];

export const PLAN_STATUS = {
  pending: { label: 'Waiting', tone: 'neutral' },
  running: { label: 'Planning', tone: 'indigo' },
  completed: { label: 'Completed', tone: 'primary' },
  failed: { label: 'Failed', tone: 'danger' },
};

export const SAMPLE_NOTICE =
  'Hotels are fictional. Prices, timings and availability are sample estimates in PKR, not live information.';

export const WEATHER_SOURCES = {
  local_monthly_estimate: 'Sample monthly averages',
  open_meteo_forecast: 'Open-Meteo forecast',
};
