"""Build only the sampler-side native opening inspector."""
from argparse import ArgumentParser
import shutil

from run import ASSET, HERE, ROOT, open_pin, output, pin, read, save
from build21 import change, compile_native

SOURCE_END = '''    let initialize = crate::perf21_clock::span("entrance_initialize_ns");'''
SPLIT = '''    enter(&driver, &frame, q, prefix, requested_act)
}

fn enter(driver: &Driver, frame: &Frame, q: &Value, prefix: &[Value], requested_act: u8)
    -> Result<(Driver,Frame,Value), &'static str> {
    let initialize = crate::perf21_clock::span("entrance_initialize_ns");'''


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--previous-target")
    args = cli.parse_args()
    parent = ASSET/"experiment-logs/rep22-act2-1/hive-progress-v1"
    reference = parent/"artifact.json"
    pins = read(reference)
    for item in [pins["binary"], *pins["source"]]:
        open_pin(item)
    tree = output()/"source"
    shutil.copytree(parent/"source", tree)
    module = tree/"src/outer_build.rs"
    module.write_bytes((change(module.read_text("utf8"), SOURCE_END, SPLIT)
                        + (HERE/"open_module.rs").read_text("utf8")).encode())
    cargo = tree/"Cargo.toml"
    with cargo.open("ab") as handle:
        handle.write(b'\n[[bin]]\nname="rank02_open"\npath="src/bin/rank02_open.rs"\n')
    binary_source = tree/"src/bin/rank02_open.rs"
    shutil.copyfile(HERE/binary_source.name, binary_source)
    target = ROOT/args.previous_target/"target" if args.previous_target else output()/"target"
    exe = compile_native(cargo, binary_source.stem, 4, target)
    durable = output()/exe.name
    shutil.copyfile(exe, durable)
    save(output()/"artifact.json", dict(binary=pin(durable), parent=pin(reference),
                                        changed=[pin(module), pin(cargo), pin(binary_source)]))


if __name__ == "__main__":
    main()
