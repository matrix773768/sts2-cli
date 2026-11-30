use spire_engine::entity_input::{Assets, Batch, Driver, Encoder};
fn main() {
    let assets = Assets::load();
    let mut batch = Batch::default();
    let mut encoder = Encoder::default();
    let mut driver = Driver::new(84400448);
    let frame = driver.observe();
    let first = batch.push(encoder.encode(frame.view(), &assets));
    let row = batch.data.actions[first.actions.slice()][0];
    let source = first
        .entities
        .global(row.source)
        .map(|i| batch.data.entities[i]);
    let next = driver.step(&frame, 0).unwrap();
    batch.push(encoder.encode(next.view(), &assets));
    let sample = batch.sample(0).unwrap();
    if let Some(entity) = sample.entity(row.source) {
        let name = spire_engine::entity_input::atom_text(entity.identity, &assets, sample.text);
        println!(
            "source {:?}, typed values {:?}",
            name,
            sample.values_of(entity)
        );
    }
    println!(
        "{} samples; first native menu index {}; global source {:?}",
        batch.samples.len(),
        row.native_menu_index,
        source.map(|e| e.kind)
    );
}
