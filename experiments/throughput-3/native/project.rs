//! CPython 3.10 FULL projector. The input is immutable through serialization.
use std::ffi::{c_char, c_int, c_ulonglong, c_void};
use std::ptr::{addr_of_mut, null, null_mut};

#[repr(C)]
struct Object {
    refcount: isize,
    kind: *mut c_void,
}

#[repr(C)]
struct Method {
    name: *const c_char,
    invoke: Option<unsafe extern "C" fn(*mut Object, *mut Object) -> *mut Object>,
    flags: c_int,
    description: *const c_char,
}

#[repr(C)]
struct ModuleBase {
    object: Object,
    init: *mut c_void,
    index: isize,
    copy: *mut Object,
}

#[repr(C)]
struct ModuleDef {
    base: ModuleBase,
    name: *const c_char,
    doc: *const c_char,
    size: isize,
    methods: *mut Method,
    slots: *mut c_void,
    traverse: *mut c_void,
    clear: *mut c_void,
    free: *mut c_void,
}

extern "C" {
    static mut PyDict_Type: c_void;
    static mut PyList_Type: c_void;
    static mut PyUnicode_Type: c_void;
    static mut PyExc_RecursionError: *mut Object;
    static mut PyExc_TypeError: *mut Object;
    fn PyErr_SetString(exception: *mut Object, reason: *const c_char);
    fn PyErr_Occurred() -> *mut Object;
    fn PyUnicode_GetLength(key: *mut Object) -> isize;
    fn PyUnicode_ReadChar(key: *mut Object, position: isize) -> u32;
    fn PyUnicode_CompareWithASCIIString(key: *mut Object, expected: *const c_char) -> c_int;
    fn PyDict_Next(dict: *mut Object, pos: *mut isize, key: *mut *mut Object, value: *mut *mut Object) -> c_int;
    fn PyDict_Copy(dict: *mut Object) -> *mut Object;
    fn PyDict_DelItem(dict: *mut Object, key: *mut Object) -> c_int;
    fn PyDict_SetItem(dict: *mut Object, key: *mut Object, value: *mut Object) -> c_int;
    fn PyList_GetItem(list: *mut Object, pos: isize) -> *mut Object;
    fn PyList_SetItem(list: *mut Object, pos: isize, item: *mut Object) -> c_int;
    fn PyList_Size(value: *mut Object) -> isize;
    fn PyList_New(size: isize) -> *mut Object;
    fn Py_IncRef(value: *mut Object);
    fn Py_DecRef(value: *mut Object);
    fn Py_BuildValue(format: *const c_char, ...) -> *mut Object;
    fn PyModule_Create2(definition: *mut ModuleDef, version: c_int) -> *mut Object;
}

#[derive(Default)]
struct Counts {
    containers: c_ulonglong,
    edges: c_ulonglong,
    copies: c_ulonglong,
}

unsafe fn omitted(key: *mut Object) -> Option<bool> {
    if (*key).kind != addr_of_mut!(PyUnicode_Type) {
        PyErr_SetString(PyExc_TypeError, c"FULL projection requires exact string keys".as_ptr());
        return None;
    }
    let size = PyUnicode_GetLength(key);
    if size < 0 { return None; }
    if size >= 2 && PyUnicode_ReadChar(key, size-1) == b's' as u32 {
        let before = PyUnicode_ReadChar(key, size-2);
        if before == b'_' as u32 || (size >= 3 && (before == b'n' as u32 || before == b'u' as u32)
            && PyUnicode_ReadChar(key, size-3) == b'_' as u32) {
            return Some(true);
        }
    }
    let name = match size {
        6 => c"timing",
        7 => c"seconds",
        14 => c"native_profile",
        _ => return Some(false),
    };
    let result = PyUnicode_CompareWithASCIIString(key, name.as_ptr());
    if result == -1 && !PyErr_Occurred().is_null() { return None; }
    Some(result == 0)
}

/// Locally create a changed container only on its first omitted or altered edge.
unsafe fn project<const INSTRUMENTED: bool>(value: *mut Object, counts: &mut Counts, depth: usize) -> *mut Object {
    if depth > 300 {
        PyErr_SetString(PyExc_RecursionError, c"FULL projection nesting exceeds 300".as_ptr());
        return null_mut();
    }
    let kind = (*value).kind;
    let mut out: *mut Object = null_mut();
    let ok = if kind == addr_of_mut!(PyDict_Type) {
        if INSTRUMENTED { counts.containers += 1; }
        let (mut at, mut key, mut child) = (0, null_mut(), null_mut());
        loop {
            if PyDict_Next(value, &mut at, &mut key, &mut child) == 0 { break true; }
            if INSTRUMENTED { counts.edges += 1; }
            let Some(drop_key) = omitted(key) else { break false; };
            let projected = if drop_key { null_mut() } else { project::<INSTRUMENTED>(child, counts, depth+1) };
            if projected.is_null() && !drop_key { break false; }
            if drop_key || projected != child {
                if out.is_null() {
                    out = PyDict_Copy(value);
                    if out.is_null() {
                        if !projected.is_null() { Py_DecRef(projected); }
                        break false;
                    }
                    if INSTRUMENTED { counts.copies += 1; }
                }
                let status = if drop_key { PyDict_DelItem(out,key) } else { PyDict_SetItem(out,key,projected) };
                if !projected.is_null() { Py_DecRef(projected); }
                if status < 0 { break false; }
            } else {
                Py_DecRef(projected);
            }
        }
    } else if kind == addr_of_mut!(PyList_Type) {
        if INSTRUMENTED { counts.containers += 1; }
        let size = PyList_Size(value);
        let mut ok = true;
        for i in 0..size {
            if INSTRUMENTED { counts.edges += 1; }
            let child = PyList_GetItem(value, i);
            let projected = project::<INSTRUMENTED>(child, counts, depth+1);
            if projected.is_null() { ok = false; break; }
            if projected != child && out.is_null() {
                out = PyList_New(size);
                if out.is_null() { Py_DecRef(projected); ok = false; break; }
                if INSTRUMENTED { counts.copies += 1; }
                for j in 0..i {
                    let original = PyList_GetItem(value, j);
                    Py_IncRef(original);
                    PyList_SetItem(out, j, original);
                }
            }
            if out.is_null() { Py_DecRef(projected); }
            else { PyList_SetItem(out, i, projected); }
        }
        ok
    } else { true };
    if !ok {
        if !out.is_null() { Py_DecRef(out); }
        return null_mut();
    }
    if out.is_null() {
        Py_IncRef(value);
        value
    } else { out }
}

unsafe extern "C" fn projection(_: *mut Object, value: *mut Object) -> *mut Object {
    project::<false>(value, &mut Counts::default(), 0)
}

unsafe extern "C" fn projection_counts(_: *mut Object, value: *mut Object) -> *mut Object {
    let mut counts = Counts::default();
    let result = project::<true>(value, &mut counts, 0);
    if result.is_null() { return null_mut(); }
    Py_BuildValue(c"(NKKK)".as_ptr(), result, counts.containers, counts.edges, counts.copies)
}

static mut METHODS: [Method; 3] = [
    Method { name:c"project".as_ptr(),invoke:Some(projection),flags:8,description:null() },
    Method { name:c"counts".as_ptr(),invoke:Some(projection_counts),flags:8,description:null() },
    Method { name:null(),invoke:None,flags:0,description:null() },
];
static mut MODULE: ModuleDef = ModuleDef {
    base:ModuleBase {object:Object {refcount:1,kind:null_mut()},init:null_mut(),index:0,copy:null_mut()},
    name:c"tp3_native".as_ptr(),doc:null(),size:-1,methods:addr_of_mut!(METHODS).cast(),
    slots:null_mut(),traverse:null_mut(),clear:null_mut(),free:null_mut(),
};

#[no_mangle]
unsafe extern "C" fn PyInit_tp3_native() -> *mut Object {
    PyModule_Create2(addr_of_mut!(MODULE),1013)
}
