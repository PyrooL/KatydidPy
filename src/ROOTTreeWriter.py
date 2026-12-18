from pathlib import Path
import uproot

class ROOTTreeWriter:
    def __init__(
        self, 
        output_file: str | Path = "tree_output.root",
        file_flag: str = "recreate",
    ):
        self.output_file = Path(output_file)
        self.file_flag = file_flag.lower()
        self.trees = {}
        if self.file_flag not in ["recreate", "create", "update"]:
            raise ValueError(f"Invalid file flag: {self.file_flag}")

    def add_tree(self, name: str, data: dict[str, list]):
        self.trees[name] = data
    
    def write(self, file_flag = None):
        if file_flag is None:
            file_flag = self.file_flag
        write_fn = {
            "create": uproot.create,
            "recreate": uproot.recreate,
            "update": uproot.update
        }[file_flag]
        with write_fn(self.output_file) as f:
            for name, data in self.trees.items():
                f[name] = data
        self.trees.clear()

