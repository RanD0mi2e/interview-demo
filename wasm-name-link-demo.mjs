// 一个 58 字节的手写 wasm 模块，用来观察"基于名字的 import/export"到底发生了什么。
//
// 它等价于:
//   (import "env" "log" (func $log (param i32)))
//   (func (export "add") (param i32 i32) (result i32)
//     local.get 0
//     local.get 1
//     i32.add)
//
// 注意 $log 导入了但从来没被调用 —— 目的就是让 import 表是"声明式"的，
// 而不是"用到才连"的。

const hex =
  '0061736d01000000' + // magic + version
  '010b0260017f0060027f7f017f' + // type: 2 个签名 (i32)->() 和 (i32,i32)->(i32)
  '020b0103656e76036c6f670000' + // import: "env"."log" : func type 0
  '03020101' + // function: 本模块有 1 个函数, 用 type 1
  '070701036164640001' + // export: "add" : func index 1
  '0a09010700200020016a0b'; // code: local.get 0, local.get 1, i32.add

const bytes = Uint8Array.from(hex.match(/../g), (b) => parseInt(b, 16));
console.log('模块大小:', bytes.length, '字节\n');

const mod = new WebAssembly.Module(bytes);

// ── 反射：名字就是全部信息 ──────────────────────────────
console.log('Module.imports() =', WebAssembly.Module.imports(mod));
console.log('Module.exports() =', WebAssembly.Module.exports(mod));
console.log();

// ── 实例化：按 (module, field) 两级名字查表 ───────────────
const calls = [];
const inst = new WebAssembly.Instance(mod, {
  env: { log: (v) => calls.push(v) },
});

console.log('exports.add(2, 3) =', inst.exports.add(2, 3));
console.log('exports 原型是 null 吗:', Object.getPrototypeOf(inst.exports) === null);
console.log('add 的属性描述符:', Object.getOwnPropertyDescriptor(inst.exports, 'add'));
console.log();

// ── 名字对不上会怎样 ─────────────────────────────────
const probe = (label, imports) => {
  try {
    new WebAssembly.Instance(mod, imports);
    console.log(`${label}: 成功`);
  } catch (e) {
    console.log(`${label}: ${e.constructor.name} — ${e.message}`);
  }
};

probe('空 importObject          ', {});
probe('模块名大小写不符 ENV      ', { ENV: { log: () => {} } });
probe('字段名写错 logx          ', { env: { logx: () => {} } });
probe('"env" 不是对象（是函数）   ', { env: () => {} });
probe('字段不是函数（给了个数字） ', { env: { log: 42 } });
probe('多余字段被忽略            ', { env: { log: () => {}, unused: 1 }, extra: {} });
probe('原型链上能找到也算         ', Object.create({ env: { log: () => {} } }));
console.log();

// ── JS 函数的 arity 会被校验吗 ───────────────────────
console.log('导入 log 声明的签名是 (i32) -> ()');
probe('给了 0 参的 JS 函数        ', { env: { log: () => {} } });
probe('给了 3 参的 JS 函数        ', { env: { log: (a, b, c) => {} } });
probe('给了 ...rest 的箭头函数    ', { env: { log: (...a) => {} } });
