use splendor_engine::server::run_server;
use std::env;
use std::path::PathBuf;

fn main() {
    let args: Vec<String> = env::args().collect();
    let mut port = env::var("PORT").unwrap_or_else(|_| "8787".into());
    let mut weights: Option<String> = None;
    let mut web_dist: Option<PathBuf> = None;

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--port" if i + 1 < args.len() => {
                port = args[i + 1].clone();
                i += 2;
            }
            "--weights" if i + 1 < args.len() => {
                weights = Some(args[i + 1].clone());
                i += 2;
            }
            "--web-dist" if i + 1 < args.len() => {
                web_dist = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            _ => i += 1,
        }
    }

    let addr = format!("127.0.0.1:{}", port);
    run_server(&addr, weights, web_dist);
}
