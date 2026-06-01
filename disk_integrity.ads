package Disk_Integrity is
   procedure Create_Baseline
     (Root_Dir      : String;
      Baseline_Path : String;
      Block_Size    : Positive := 4096;
      Max_Files     : Positive := 2000);

   procedure Verify_Against_Baseline
     (Root_Dir      : String;
      Baseline_Path : String;
      Block_Size    : Positive := 4096;
      Max_Files     : Positive := 2000);
end Disk_Integrity;
