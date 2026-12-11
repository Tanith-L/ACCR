export interface Topic {
  id: string;
  name: string;
  icon: string | null;
  sortOrder: number;
}

export interface PathLesson {
  id: string;
  title: string;
  estMinutes: number;
  sortOrder: number;
}

export interface PathSubtopic {
  id: string;
  name: string;
  sortOrder: number;
  lessons: PathLesson[];
}

export interface LearningPath {
  subtopics: PathSubtopic[];
  lessonIds: string[];
}

export interface LessonPage {
  order: number;
  body: string;
}

export interface LessonImage {
  mediaId: string;
  /** The lesson page (`LessonPage.order`) the image belongs to. */
  page: number;
  /** Path in the public `media` Storage bucket. */
  path: string;
  altText: string;
  credit: string | null;
}

export interface Lesson {
  id: string;
  version: number;
  subtopicId: string;
  sortOrder: number;
  title: string;
  estMinutes: number;
  pages: LessonPage[];
  keyTakeaways: string[];
  images: LessonImage[];
  updatedAt: string;
}

export interface QuizItem {
  id: string;
  lessonId: string;
  question: string;
  options: string[];
  /** 0-based index into `options`. */
  answer: number;
  feedback: string | null;
}

export interface ImageHotspot {
  id: string;
  label: string;
  lessonId: string;
  /** Normalized 0-1 box against the uncropped image. A polygon is reduced to its bounding box. */
  bounds: { x: number; y: number; width: number; height: number };
}

export interface TopicImageMap {
  topicId: string;
  image: { id: string; path: string; altText: string; credit: string | null };
  imageWidth: number;
  imageHeight: number;
  /** Identifies the exact image, since coordinates only fit the file they were made for. */
  imageSha256: string;
  hotspots: ImageHotspot[];
}
