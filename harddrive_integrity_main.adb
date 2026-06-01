with Ada.Command_Line; use Ada.Command_Line;
with Ada.Exceptions; use Ada.Exceptions;
with Ada.Text_IO; use Ada.Text_IO;
with Disk_Integrity;

procedure Harddrive_Integrity_Main is
   function Arg_Or_Default (Position : Positive; Default : Positive) return Positive is
   begin
      if Argument_Count >= Position then
         return Positive'Value (Argument (Position));
      end if;
      return Default;
   exception
      when Constraint_Error =>
         raise Constraint_Error with "Invalid numeric argument at position" & Integer'Image (Position);
   end Arg_Or_Default;

   procedure Print_Usage is
   begin
      Put_Line ("Usage:");
      Put_Line ("  harddrive_integrity_main baseline <root_dir> <baseline_file> [block_size] [max_files]");
      Put_Line ("  harddrive_integrity_main verify   <root_dir> <baseline_file> [block_size] [max_files]");
   end Print_Usage;
begin
   if Argument_Count < 3 then
      Print_Usage;
      return;
   end if;

   declare
      Mode      : constant String := Argument (1);
      Root_Dir  : constant String := Argument (2);
      Base_File : constant String := Argument (3);
      Block_Size : constant Positive := Arg_Or_Default (4, 4096);
      Max_Files  : constant Positive := Arg_Or_Default (5, 2000);
   begin
      if Mode = "baseline" then
         Disk_Integrity.Create_Baseline
           (Root_Dir      => Root_Dir,
            Baseline_Path => Base_File,
            Block_Size    => Block_Size,
            Max_Files     => Max_Files);
      elsif Mode = "verify" then
         Disk_Integrity.Verify_Against_Baseline
           (Root_Dir      => Root_Dir,
            Baseline_Path => Base_File,
            Block_Size    => Block_Size,
            Max_Files     => Max_Files);
      else
         Print_Usage;
      end if;
   end;
exception
   when E : others =>
      Put_Line ("Error: " & Exception_Message (E));
      Set_Exit_Status (Failure);
end Harddrive_Integrity_Main;
