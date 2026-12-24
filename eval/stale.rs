
// Run after seeding one real flow. Timed return of an answer from epoch one.
#[test]
fn dpc_stale_driver() {
    let home = std::path::PathBuf::from(std::env::var("DPC_HOME").unwrap());
    let _pool = StorePool::open(&home).unwrap();
    let mut db = Connection::open(home.join("sei.db")).unwrap();
    println!("DPC ready");
    let mut line=String::new();
    std::io::stdin().read_line(&mut line).unwrap();
    for epoch in [1i64,2] {
        for guard in [false,true] {
            for (name,result) in [
                ("next", Stepped::Next(1,Box::new(Next::read(&json!({"done":"old"})).unwrap()))),
                ("failed",Stepped::Failed("old error".into())),
                ("refused",Stepped::Refused("old refusal".into())),
            ] {
                let tx = db.transaction().unwrap();
                tx.execute("UPDATE plugin_flows SET phase='ready',why_json='\"late\"'", []).unwrap();
                tx.execute("UPDATE plugins SET generation=?", [epoch]).unwrap();
                let id: String = tx.query_row("SELECT id FROM plugin_flows",[],|r|r.get(0)).unwrap();
                let observed:i64=tx.query_row("SELECT generation FROM plugins",[],|r|r.get(0)).unwrap();
                // Experimental envelope check at the same transaction boundary.
                let accepted=(!guard || observed==1) && step(&tx,parse(id).unwrap(),1,&result).unwrap();
                let revision:i64=tx.query_row("SELECT revision FROM plugin_flows",[],|r|r.get(0)).unwrap();
                println!("TRACE {epoch},{guard},{name},{accepted},{revision}");
                tx.rollback().unwrap();
            }
        }
    }
}
