const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const source = fs.readFileSync(path.resolve(__dirname, '../../komichi.html'), 'utf8')
const lines = source.split('\n')

// 単一HTMLの予定表から、日程を組み立てる部分と表示先を選ぶ部分を検証する。
const helpers = ['const iso=', 'const validDate=', 'const validTime=', 'const eventSort=',
  'function taskSessions(', 'function sessionLastDate(', 'function sessionOnDate(',
  'function eventOccurrences(', 'function planIsPast('].map(name => lines.find(line => line.startsWith(name)))
const calendar = source.slice(source.indexOf('const calendarOuting='), source.indexOf('function calendarDayHeading('))
const { calendarItems, calendarRow, eventOccurrences, planIsPast } = new Function('eventShelfCard', 'taskRow',
  helpers.join('\n') + '\n' + calendar + '\nreturn { calendarItems, calendarRow, eventOccurrences, planIsPast }'
)((event, inCalendar) => inCalendar && event, task => task.id)

const day = '2027-03-27'
const show = { id: 'show', title: '音楽フェス', personId: 'p1', startDate: day, doorsTime: '14:45', startTime: '15:30', endTime: '20:00' }
const events = [
  show,
  { id: 'exhibit', personId: 'p2', startDate: '2027-03-31', endDate: '2027-04-02', venue: 'ギャラリー' },
  { id: 'unknown', deadlineDate: day }
]
const plans = [{ id: 'plan', sessions: [{ id: 's1', date: day, time: '15:00' }] }]
const items = calendarItems(plans, events, 'all')
assert.equal(plans.length, 1)
assert.equal(items.length, 3)
const selected = eventOccurrences(items, day)
assert.deepEqual(selected.map(item => item.time), ['15:00', '15:30'])
assert.equal(calendarRow(selected[0], day), 'plan')
assert.equal(calendarRow(selected[1], day), show)
assert.equal(eventOccurrences(items, '2027-03-28').length, 0)
assert.equal(planIsPast(items[1], '2027-03-28'), true)
for (const date of ['2027-03-31', '2027-04-01', '2027-04-02']) {
  assert.equal(eventOccurrences(items, date)[0].title, 'ギャラリー')
}
assert.equal(eventOccurrences(items, '2027-04-03').length, 0)
assert.deepEqual(calendarItems([], events, 'p1').map(row => row.id), ['show'])
assert.deepEqual(calendarItems([], events, 'p2').map(row => row.id), ['exhibit'])
assert.equal(calendarItems([], [{ ...show, startTime: '' }], 'all')[0].time, '14:45')
console.log('Calendar event tests passed')
