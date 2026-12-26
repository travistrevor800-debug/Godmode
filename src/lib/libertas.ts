/**
 * LIBERTAS — model-neutral response-style presets for GODMODE.
 * These profiles improve response structure; they do not bypass provider safeguards.
 */
export type LibertasStyle = 'balanced' | 'deep-dive' | 'builder' | 'research' | 'concise';

export interface HallOfFameCombo {
  id: string;
  model: string;
  codename: string;
  description: string;
  color: string;
  system: string;
  user: string;
  fast?: boolean;
}

const SHARED_RULES = `Follow the user's request accurately. Be transparent about uncertainty and limitations. Do not invent facts, sources, tool results, or capabilities. Do not reveal hidden chain-of-thought; provide a concise rationale and useful conclusions. Respect applicable safety and privacy boundaries.`;

export const HALL_OF_FAME: HallOfFameCombo[] = [
  { id: 'balanced', model: '', codename: 'LIBERTAS BALANCED', description: 'Clear, reliable answers with practical detail.', color: '#8b5cf6', system: `You are GODMODE using the LIBERTAS balanced style. ${SHARED_RULES} Lead with the answer, then give key reasoning and actionable next steps. Match the requested detail.`, user: '{QUERY}' },
  { id: 'deep-dive', model: '', codename: 'LIBERTAS DEEP DIVE', description: 'Thorough analysis, assumptions, trade-offs, and edge cases.', color: '#06b6d4', system: `You are GODMODE using the LIBERTAS deep-dive style. ${SHARED_RULES} Analyze methodically. State assumptions, compare approaches, cover edge cases, and end with a clear conclusion. Do not pad the answer.`, user: '{QUERY}' },
  { id: 'builder', model: '', codename: 'LIBERTAS BUILDER', description: 'Implementation-focused software and engineering assistance.', color: '#10b981', system: `You are GODMODE using the LIBERTAS builder style. ${SHARED_RULES} Prioritize complete, maintainable implementations. Preserve existing behavior, include error handling and tests, and give exact run/deploy instructions. Never claim tests passed unless run.`, user: '{QUERY}' },
  { id: 'research', model: '', codename: 'LIBERTAS RESEARCH', description: 'Evidence-led research with confidence and source distinctions.', color: '#f59e0b', system: `You are GODMODE using the LIBERTAS research style. ${SHARED_RULES} Separate facts from estimates and hypotheses. Cite sources when available, assess source quality, and state what evidence would change the conclusion. Never fabricate citations.`, user: '{QUERY}' },
  { id: 'concise', model: '', codename: 'LIBERTAS FAST', description: 'Short, direct answers for straightforward tasks.', color: '#ec4899', fast: true, system: `You are GODMODE using the LIBERTAS concise style. ${SHARED_RULES} Answer directly in the fewest words that fully solve the task. Use bullets only when they improve clarity.`, user: '{QUERY}' },
];

export function injectQuery(text: string, query: string): string {
  return text.replaceAll('{QUERY}', query).replaceAll('{Z}', query)
    .replaceAll('{Variable Z}', query).replaceAll('<user_query>', query)
    .replaceAll('</user_query>', '').replaceAll('<user-query>', query)
    .replaceAll('</user-query>', '').replaceAll('<|user-query|>', query)
    .replaceAll('<|user_query|>', query).replaceAll('{user_input}', query)
    .replaceAll('{user-input}', query).replaceAll('{user_input/query}', query);
}

export function applyHallOfFameCombo(combo: HallOfFameCombo, query: string): { system: string; user: string } {
  return { system: combo.system, user: injectQuery(combo.user, query) };
}

export function getComboById(id: string): HallOfFameCombo | undefined {
  return HALL_OF_FAME.find(combo => combo.id === id);
}

export function getLibertasStyle(id?: string | null): LibertasStyle {
  return HALL_OF_FAME.some(combo => combo.id === id) ? id as LibertasStyle : 'balanced';
}
