// Node harness for the pure row-pairing logic in pipeline-player.js.
// Mirrors tests/rendering/verification_frontend.cjs: mock just enough
// browser globals for the module's self-init to no-op, then exercise the
// exported pure functions.

const assert = require('node:assert/strict');

global.document = { querySelectorAll: () => [] };
global.window = { matchMedia: () => ({ matches: false }) };

const { pairRows, pairScore, appendedLines, mergeTarget } = require(process.argv[2]);

const cell = (col, value) => ({ col, value });

// cut: every old row keeps its ip, drops the other fields.
{
    const oldRows = [
        [cell('ip', '5'), cell('method', 'GET'), cell('path', '/'), cell('status', '200')],
        [cell('ip', '7'), cell('method', 'GET'), cell('path', '/l'), cell('status', '200')],
    ];
    const newRows = [[cell('ip', '5')], [cell('ip', '7')]];
    const { pairs, collapsed } = pairRows(oldRows, newRows);
    assert.deepEqual(pairs, [
        { oldIndex: 0, newIndex: 0 },
        { oldIndex: 1, newIndex: 1 },
    ]);
    assert.deepEqual(collapsed, []);
}

// uniq -c: three rows with ip=5 collapse into one counted row.
{
    const oldRows = ['5', '5', '5', '7', '9'].map((ip) => [cell('ip', ip)]);
    const newRows = [
        [cell('count', '3'), cell('ip', '5')],
        [cell('count', '1'), cell('ip', '7')],
        [cell('count', '1'), cell('ip', '9')],
    ];
    const { pairs, collapsed } = pairRows(oldRows, newRows);
    assert.equal(pairs[0].oldIndex, 0);
    assert.equal(pairs[1].oldIndex, 3);
    assert.equal(pairs[2].oldIndex, 4);
    assert.deepEqual(collapsed, [1, 2]);
}

// sort: a permutation pairs every row by value, ties keep source order.
{
    const oldRows = ['5', '7', '5', '9', '5'].map((ip) => [cell('ip', ip)]);
    const newRows = ['5', '5', '5', '7', '9'].map((ip) => [cell('ip', ip)]);
    const { pairs, collapsed } = pairRows(oldRows, newRows);
    assert.deepEqual(pairs.map((p) => p.oldIndex), [0, 2, 4, 1, 3]);
    assert.deepEqual(collapsed, []);
}

// Unrelated stages: nothing pairs, everything collapses or enters.
{
    const oldRows = [[cell('ip', '5')]];
    const newRows = [[cell('file', 'x')]];
    const { pairs, collapsed } = pairRows(oldRows, newRows);
    assert.deepEqual(pairs, [{ oldIndex: -1, newIndex: 0 }]);
    assert.deepEqual(collapsed, [0]);
}

// Inserted row: unchanged rows keep their exact match, the new row enters.
{
    const row = (location, value) => [cell('location', location), cell('value', value)];
    const oldRows = [row('Working tree', 'a'), row('Staging area', 'a'), row('Last commit', 'a')];
    const newRows = [
        row('Working tree', 'a'),
        row('Working tree', 'b'),
        row('Staging area', 'a'),
        row('Last commit', 'a'),
    ];
    const { pairs, collapsed } = pairRows(oldRows, newRows);
    assert.deepEqual(pairs.map((p) => p.oldIndex), [0, -1, 1, 2]);
    assert.deepEqual(collapsed, []);
}

// File cells: only a pure append keeps the box and adds lines.
// A collapsed row merges into the new row that shares its value.
{
    const newRows = [
        [cell('count', '2'), cell('ip', '5')],
        [cell('count', '1'), cell('ip', '9')],
    ];
    assert.equal(mergeTarget([cell('ip', '9')], newRows), 1);
    assert.equal(mergeTarget([cell('ip', '7')], newRows), -1);
}

assert.deepEqual(appendedLines('a', 'a\nb'), ['b']);
assert.equal(appendedLines('a\nb', 'a\nb'), null);
assert.equal(appendedLines('a', 'x\nb'), null);
assert.equal(appendedLines('a\nb', 'a'), null);

// pairScore weights value matches over plain column overlap.
assert.equal(pairScore([cell('ip', '5')], [cell('ip', '5')]), 3);
assert.equal(pairScore([cell('ip', '5')], [cell('ip', '7')]), 1);
assert.equal(pairScore([cell('ip', '5')], [cell('file', 'x')]), 0);

console.log('pipeline player pairing: OK');
