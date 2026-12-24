
// Research driver, appended only to a temporary git archive of the store.
#[test]
fn dpc_store_driver() {
    let home = std::path::PathBuf::from(std::env::var("DPC_HOME").unwrap());
    let pool = StorePool::open(&home).unwrap();
    let mut db = Connection::open(home.join("sei.db")).unwrap();
    println!("DPC ready");
    for line in std::io::stdin().lines() {
        let cmd = line.unwrap();
        if cmd == "stop" {break}
        let tx = db.transaction().unwrap();
        let start = std::time::Instant::now();
        if cmd == "event" {
            let evt = ChannelEvent {
                delivery:"d".into(), key:"k".into(), kind:"signal".into(),
                thread:"ci#1".into(), sender:"ci".into(), inside:true,
                title:"ci".into(), link:"".into(), said:None, pushed:None,
                at:"2026-01-01T00:00:00Z".into(), body:json!({}),
            };
            happened(&tx, "con_00000000000000000000000001", &evt).unwrap();
        }
        let batch = due(&tx,8).unwrap();
        tx.commit().unwrap();
        println!("DPC {} {}", batch.len(), start.elapsed().as_nanos());
    }
    drop(pool);
}
