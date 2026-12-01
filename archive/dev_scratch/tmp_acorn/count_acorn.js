const fs = require('fs');
const acorn = require('acorn');
const code = fs.readFileSync('../test_raw.js', 'utf8');

let depth = 0;
let stack = [];
let tokens = Array.from(acorn.tokenizer(code, {ecmaVersion: 2020, locations: true}));

for (let tok of tokens) {
    if (tok.type.label === '{') {
        depth++;
        stack.push({line: tok.loc.start.line, type: '{'});
    } else if (tok.type.label === '${') {
        depth++;
        stack.push({line: tok.loc.start.line, type: '${'});
    } else if (tok.type.label === '}') {
        let popped = stack.pop();
        depth--;
        if (depth === 1) {
            console.log("Depth reached 1 at line", tok.loc.start.line, "closing", popped);
        }
    }
}
