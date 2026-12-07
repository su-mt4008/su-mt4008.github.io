import config from '../../../course.config'
import type { Schedule } from './logic'

// Builds the schedule from course.config.ts, the one file to edit each term.
// This file holds what stays the same between terms: week topics and assignment names.
// All times are Europe/Stockholm (CET, +01:00 for the whole course period).

const at = (date: string, time: string) => `${date}T${time}:00+01:00`

export const people = { teachers: config.teachers, room: config.room }
export const hours = { start: config.sessionStart, end: config.sessionEnd }

const topics = [
  { title: 'Reproducible Analysis: Questions, Git and Quarto', hw: 'HW1' },
  { title: 'Tables and Honest Plots', hw: 'HW2' },
  { title: 'Cleaning and Exploring Messy Data', hw: 'HW3' },
  { title: 'Combining Data: Joins and Databases', hw: 'HW4' },
  // TODO(owner): guest lecture in HT26? Add it as `note`.
  { title: 'Data from the Web', hw: 'HW5' },
  { title: 'Text as Data: An Introduction to LLMs for Data Collection', note: 'optional, recommended' },
]

const assignmentNames = ['Your first reproducible report', 'Tables and plots', 'Cleaning and exploring messy data', 'Joins and SQL', 'Data from the Web']

// The first session introduces the course. After that every session is work time, and Mondays start with a walkthrough.
const sessionLabel = (date: string, i: number) => {
  if (i === 0) return 'Course introduction'
  return new Date(`${date}T12:00:00Z`).getUTCDay() === 1 ? 'Walkthrough and work session' : 'Work session'
}
const session = (date: string, i: number) => ({
  at: at(date, config.sessionStart),
  end: at(date, config.sessionEnd),
  label: sessionLabel(date, i),
  place: `in ${config.roomShort}`,
})

const presentationsWhen = () => {
  const p = config.presentations
  return p.date ? { at: at(p.date, p.start), end: at(p.date, p.end) } : { tbd: p.note }
}

// An assignment marked `ready: false` gets no link, so it is listed but not opened.
export const toAssignments = (list: typeof config.assignments): Schedule['assignments'] =>
  list.map((a, i) => ({
    id: `HW${i + 1}`,
    name: assignmentNames[i],
    link: a.ready ? `/homework/${i + 1}` : undefined,
    due: at(a.due, '23:59'),
    peerDue: at(a.peerReview, '23:59'),
    finalDue: at(a.final, '23:59'),
  }))

export const schedule: Schedule = {
  provisional: config.provisional,
  weeks: topics.map((t, i) => ({ n: i + 1, start: config.weekStarts[i], link: `/lectures/week-${i + 1}`, ...t })),
  assignments: toAssignments(config.assignments),
  sessions: config.sessionDates.map(session),
  events: [
    { kind: 'proposal', at: at(config.proposal.due, config.proposal.time), title: 'Project proposal', link: '/project#proposal', blurb: 'Your group, scope and target grade, handed in on Moodle.' },
    { kind: 'project', at: at(config.project.due, config.project.time), title: 'Project', link: '/project', blurb: 'A group data science project, reproducible from start to finish.' },
    { kind: 'exam', at: at(config.exam.date, config.exam.start), end: at(config.exam.date, config.exam.end), title: 'Exam', link: '/exam/', blurb: 'Written, on campus. Register in Ladok first.' },
    { kind: 'presentation', ...presentationsWhen(), title: 'Presentations', link: '/project', blurb: 'A 15–20 minute talk per group. Attendance is compulsory.' },
  ],
  links: config.links,
}
