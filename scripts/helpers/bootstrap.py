import argparse, importlib.util, os, sys

def import_module_from_path(path):
    spec = importlib.util.spec_from_file_location("job_module", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    key = os.environ.get("TAVILY_API_KEY", "")
    if not key:
        print("Warning: TAVILY_API_KEY not set, using demo mode")
        key = "demo-key"
    
    try:
        mod = import_module_from_path(args.script)
        mod.run(args.input, args.output, key, qps=2)
        print("Completed successfully.")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)