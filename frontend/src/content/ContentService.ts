import type { LearningPath, Lesson, QuizItem, Topic, TopicImageMap } from './types';

export interface ContentService {
  getTopics(): Promise<Topic[]>;
  getLearningPath(topicId: string): Promise<LearningPath>;
  getLesson(lessonId: string): Promise<Lesson | null>;
  getQuiz(lessonId: string): Promise<QuizItem[]>;
  getTopicImageMap(topicId: string): Promise<TopicImageMap | null>;
}

/** Decided by HTTP status, never by message text (api-contract.md §4). */
export type ContentErrorCode = 'NETWORK' | 'CONFIG' | 'BAD_REQUEST' | 'UNKNOWN';

export class ContentError extends Error {
  constructor(public code: ContentErrorCode, message: string, public cause?: unknown) {
    super(message);
    this.name = 'ContentError';
  }
}

export function describeError(error: unknown): string {
  const code = error instanceof ContentError ? error.code : 'UNKNOWN';
  switch (code) {
    case 'NETWORK':
      return 'We could not reach RheumNotes. Check your connection and try again.';
    case 'CONFIG':
      return 'The app is not set up correctly. Please contact the RheumNotes team.';
    default:
      return 'Something went wrong while loading this content.';
  }
}
