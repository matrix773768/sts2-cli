"""Publish the same native planner with open admission as the default for search jobs."""

from build_open import DEST, compile_engine, replace, shutil, default_admission

RELEASE = DEST.with_name("rep12a1-default-v1")


def main():
    engine = RELEASE / "engine"
    shutil.copytree(DEST / "engine", engine, dirs_exist_ok=False)
    p = engine / "Cargo.toml"
    p.write_text(replace(p.read_text(), 'name="rep12a1"', 'name="rep12a1_default"'))
    p = engine / "src/bin/collect.rs"
    s = p.read_text()
    p.write_text(default_admission(s))
    compile_engine(RELEASE, "rep12a1_default")


if __name__ == "__main__":
    main()
