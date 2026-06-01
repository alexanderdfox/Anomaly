with Ada.Containers.Indefinite_Hashed_Maps;
with Ada.Directories;
with Ada.Streams;
with Ada.Streams.Stream_IO;
with Ada.Strings.Fixed;
with Ada.Strings.Hash;
with Ada.Strings.Unbounded; use Ada.Strings.Unbounded;
with Ada.Text_IO; use Ada.Text_IO;
with Interfaces;

package body Disk_Integrity is
   use Ada.Directories;
   use Interfaces;

   package Digest_Maps is new Ada.Containers.Indefinite_Hashed_Maps
     (Key_Type        => String,
      Element_Type    => String,
      Hash            => Ada.Strings.Hash,
      Equivalent_Keys => "=");

   function To_Hex (Value : Unsigned_64) return String is
      Hex : constant array (Unsigned_64 range 0 .. 15) of Character := "0123456789abcdef";
      V   : Unsigned_64 := Value;
      R   : String (1 .. 16);
   begin
      for I in reverse R'Range loop
         R (I) := Hex (V and 16#F#);
         V := Shift_Right (V, 4);
      end loop;
      return R;
   end To_Hex;

   function Relative_Path (Root : String; Full : String) return String is
      Prefix : constant String := (if Root (Root'Last) = Directory_Separator then Root else Root & Directory_Separator);
   begin
      if Full'Length >= Prefix'Length and then Full (Full'First .. Full'First + Prefix'Length - 1) = Prefix then
         return Full (Full'First + Prefix'Length .. Full'Last);
      end if;
      return Full;
   end Relative_Path;

   function Trimmed_Image (N : Natural) return String is
   begin
      return Ada.Strings.Fixed.Trim (Natural'Image (N), Ada.Strings.Both);
   end Trimmed_Image;

   function Hash_File_Blocks
     (File_Path  : String;
      Rel_Path   : String;
      Block_Size : Positive;
      Map        : in out Digest_Maps.Map) return Natural
   is
      F           : Ada.Streams.Stream_IO.File_Type;
      Buffer      : Ada.Streams.Stream_Element_Array (1 .. Ada.Streams.Stream_Element_Offset (Block_Size));
      Last        : Ada.Streams.Stream_Element_Offset;
      Block_Index : Natural := 0;
      Count       : Natural := 0;
      FNV_Offset  : constant Unsigned_64 := 16#CBF29CE484222325#;
      FNV_Prime   : constant Unsigned_64 := 16#00000100000001B3#;
   begin
      Ada.Streams.Stream_IO.Open (F, Ada.Streams.Stream_IO.In_File, File_Path);

      while not Ada.Streams.Stream_IO.End_Of_File (F) loop
         declare
            H : Unsigned_64 := FNV_Offset;
         begin
            Ada.Streams.Stream_IO.Read (F, Buffer, Last);
            for I in Buffer'First .. Last loop
               H := H xor Unsigned_64 (Buffer (I));
               H := H * FNV_Prime;
            end loop;
            Map.Include (Rel_Path & ":" & Trimmed_Image (Block_Index), To_Hex (H));
            Block_Index := Block_Index + 1;
            Count := Count + 1;
         end;
      end loop;

      if Count = 0 then
         Map.Include (Rel_Path & ":0", To_Hex (FNV_Offset));
         Count := 1;
      end if;

      Ada.Streams.Stream_IO.Close (F);
      return Count;
   exception
      when others =>
         if Ada.Streams.Stream_IO.Is_Open (F) then
            Ada.Streams.Stream_IO.Close (F);
         end if;
         raise;
   end Hash_File_Blocks;

   procedure Scan_Into_Map
     (Root          : String;
      Dir_Path      : String;
      Block_Size    : Positive;
      Max_Files     : Positive;
      Map           : in out Digest_Maps.Map;
      File_Count    : in out Natural;
      Block_Count   : in out Natural)
   is
      Search : Search_Type;
      Ent    : Directory_Entry_Type;
      Kind_V : File_Kind;
   begin
      Start_Search
        (Search    => Search,
         Directory => Dir_Path,
         Pattern   => "*",
         Filter    => (Ordinary_File => True, Directory => True, Special_File => False));

      while More_Entries (Search) loop
         Get_Next_Entry (Search, Ent);
         Kind_V := Kind (Ent);
         declare
            Name : constant String := Simple_Name (Ent);
            Full : constant String := Full_Name (Ent);
         begin
            if Kind_V = Directory and then Name /= "." and then Name /= ".." then
               Scan_Into_Map (Root, Full, Block_Size, Max_Files, Map, File_Count, Block_Count);
            elsif Kind_V = Ordinary_File then
               if File_Count < Max_Files then
                  File_Count := File_Count + 1;
                  Block_Count := Block_Count + Hash_File_Blocks (Full, Relative_Path (Root, Full), Block_Size, Map);
               end if;
            end if;
         end;
      end loop;

      End_Search (Search);
   end Scan_Into_Map;

   procedure Build_Map
     (Root_Dir    : String;
      Block_Size  : Positive;
      Max_Files   : Positive;
      Map         : in out Digest_Maps.Map;
      File_Count  : out Natural;
      Block_Count : out Natural)
   is
      Root : constant String := Full_Name (Root_Dir);
      F    : Natural := 0;
      B    : Natural := 0;
   begin
      if not Exists (Root) or else Kind (Root) /= Directory then
         raise Constraint_Error with "Root path does not exist or is not a directory: " & Root_Dir;
      end if;

      Scan_Into_Map
        (Root       => Root,
         Dir_Path   => Root,
         Block_Size => Block_Size,
         Max_Files  => Max_Files,
         Map        => Map,
         File_Count => F,
         Block_Count => B);
      File_Count := F;
      Block_Count := B;
   end Build_Map;

   procedure Write_Baseline
     (Path        : String;
      Root_Dir    : String;
      Block_Size  : Positive;
      Max_Files   : Positive;
      File_Count  : Natural;
      Block_Count : Natural;
      Map         : Digest_Maps.Map)
   is
      Outf : File_Type;
   begin
      Create (Outf, Out_File, Path);
      Put_Line (Outf, "# root=" & Full_Name (Root_Dir));
      Put_Line (Outf, "# block_size=" & Trimmed_Image (Block_Size));
      Put_Line (Outf, "# max_files=" & Trimmed_Image (Max_Files));
      Put_Line (Outf, "# file_count=" & Trimmed_Image (File_Count));
      Put_Line (Outf, "# block_count=" & Trimmed_Image (Block_Count));

      for C in Map.Iterate loop
         Put_Line (Outf, Digest_Maps.Key (C) & "=" & Digest_Maps.Element (C));
      end loop;
      Close (Outf);
   end Write_Baseline;

   procedure Load_Baseline (Path : String; Map : in out Digest_Maps.Map) is
      Inp  : File_Type;
      Line : String (1 .. 4096);
      Last : Natural;
   begin
      Open (Inp, In_File, Path);
      while not End_Of_File (Inp) loop
         Get_Line (Inp, Line, Last);
         if Last > 0 then
            declare
               S  : constant String := Line (1 .. Last);
               Eq : Natural := 0;
            begin
               if S (S'First) /= '#' then
                  for I in S'Range loop
                     if S (I) = '=' then
                        Eq := I;
                        exit;
                     end if;
                  end loop;
                  if Eq > 0 and then Eq < S'Last then
                     Map.Include (S (S'First .. Eq - 1), S (Eq + 1 .. S'Last));
                  end if;
               end if;
            end;
         end if;
      end loop;
      Close (Inp);
   end Load_Baseline;

   procedure Create_Baseline
     (Root_Dir      : String;
      Baseline_Path : String;
      Block_Size    : Positive := 4096;
      Max_Files     : Positive := 2000)
   is
      M          : Digest_Maps.Map;
      File_Count : Natural := 0;
      Blocks     : Natural := 0;
   begin
      Build_Map (Root_Dir, Block_Size, Max_Files, M, File_Count, Blocks);
      Write_Baseline (Baseline_Path, Root_Dir, Block_Size, Max_Files, File_Count, Blocks, M);
      Put_Line
        ("Baseline created. files="
         & Trimmed_Image (File_Count)
         & " blocks="
         & Trimmed_Image (Blocks)
         & " path="
         & Baseline_Path);
   end Create_Baseline;

   procedure Verify_Against_Baseline
     (Root_Dir      : String;
      Baseline_Path : String;
      Block_Size    : Positive := 4096;
      Max_Files     : Positive := 2000)
   is
      Baseline   : Digest_Maps.Map;
      Current    : Digest_Maps.Map;
      File_Count : Natural := 0;
      Blocks     : Natural := 0;
      Added      : Natural := 0;
      Removed    : Natural := 0;
      Modified   : Natural := 0;
   begin
      Load_Baseline (Baseline_Path, Baseline);
      Build_Map (Root_Dir, Block_Size, Max_Files, Current, File_Count, Blocks);

      for C in Baseline.Iterate loop
         declare
            K : constant String := Digest_Maps.Key (C);
            V : constant String := Digest_Maps.Element (C);
         begin
            if not Current.Contains (K) then
               Removed := Removed + 1;
               Put_Line ("[removed] " & K);
            elsif Current.Element (K) /= V then
               Modified := Modified + 1;
               Put_Line ("[modified] " & K);
            end if;
         end;
      end loop;

      for C in Current.Iterate loop
         declare
            K : constant String := Digest_Maps.Key (C);
         begin
            if not Baseline.Contains (K) then
               Added := Added + 1;
               Put_Line ("[added] " & K);
            end if;
         end;
      end loop;

      Put_Line
        ("Verification complete. added="
         & Trimmed_Image (Added)
         & " removed="
         & Trimmed_Image (Removed)
         & " modified="
         & Trimmed_Image (Modified)
         & " scanned_files="
         & Trimmed_Image (File_Count));
   end Verify_Against_Baseline;
end Disk_Integrity;
