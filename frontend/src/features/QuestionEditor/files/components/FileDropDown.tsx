import type { Dispatch } from "react";

import { DropDown } from "../../../../components/DropDown";
import type { FilePayload } from "../../../../types/fileTypes";

type FileDropDownProps = {
  files: FilePayload[];
  activeFile: FilePayload;
  setActive: Dispatch<FilePayload>;
};

export default function FileDropDown({
  files,
  activeFile,
  setActive,
}: FileDropDownProps) {
  const handleSelect = (val: string) => {
    const nextFile = files.find((v) => v.filename === val) ?? files[0];
    setActive(nextFile);
  };
  return (
    <div className="min-w-55 flex-1">
      <DropDown
        label="Question Files"
        options={files.map((f) => f.filename)}
        selected={activeFile.filename}
        setSelected={handleSelect}
      />
    </div>
  );
}
