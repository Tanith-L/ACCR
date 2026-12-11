import type { ContentService } from './ContentService';
import type { LearningPath, Topic } from './types';

export interface CourseTopic {
  topic: Topic;
  path: LearningPath;
}

export async function getCourse(service: ContentService): Promise<CourseTopic[]> {
  const topics = await service.getTopics();
  const paths = await Promise.all(topics.map((t) => service.getLearningPath(t.id).catch(() => null)));
  return topics.map((topic, i) => ({ topic, path: paths[i] ?? { subtopics: [], lessonIds: [] } }));
}

export async function hasQuiz(service: ContentService, lessonIds: string[]): Promise<boolean> {
  const quizzes = await Promise.all(lessonIds.map((id) => service.getQuiz(id).catch(() => [])));
  return quizzes.some((q) => q.length > 0);
}
