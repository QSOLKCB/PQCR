with Ada.Text_IO;
with Archive_Policy; use Archive_Policy;

procedure Test_Policy is
   Good : Inventory;
   F    : Inventory;
   Line : Buffer := (others => '0');
   Runs : Natural := 0;

   procedure Expect
     (Files : Inventory; Expected : Outcome; Trusted : Boolean := True;
      Check : Verdict := Verified)
   is
      R : constant Result := Inspect (Files, Trusted, Check, Line);
   begin
      if R.Status /= Expected then
         raise Program_Error with Expected'Image & " got " & R.Status'Image;
      end if;
      Runs := Runs + 1;
   end Expect;

   procedure Size (Kind : Required_File; N : Natural; Expected : Outcome) is
      Copy : Inventory := Good;
   begin
      Copy.Bytes (Kind) := N;
      Expect (Copy, Expected);
   end Size;

   procedure Extra_Name (Name : String) is
      Copy : Inventory := Good;
   begin
      Add (Copy, Name, 15);
      Expect (Copy, Filename_Policy, False, Failed);
   end Extra_Name;
begin
   Line (65 .. 77) := "  sample.txt" & ASCII.LF;
   Add (Good, "manifest.sig", 3309);
   Add (Good, "sample.txt", 15);
   Add (Good, "public.key", 1952);
   Add (Good, "manifest.txt", 77);
   Expect (Good, Digest_Ready);
   for Kind in Required_File loop
      F := Good;
      F.Bytes (Kind) := Missing;
      F.Extra := True;
      Expect (F, Required_Input, False, Failed);
      Size (Kind, 0, Filename_Policy);
      Size (Kind, Natural'Last, Filename_Policy);
   end loop;
   Size (Payload, 1, Digest_Ready);
   Size (Payload, 4096, Digest_Ready);
   Size (Payload, 4097, Filename_Policy);
   Size (Public_Key, 1951, Filename_Policy);
   Size (Public_Key, 1953, Filename_Policy);
   Size (Detached_Signature, 3308, Filename_Policy);
   Size (Detached_Signature, 3310, Filename_Policy);
   Size (Manifest, 1, Manifest_Format);
   Size (Manifest, 256, Manifest_Format);
   Size (Manifest, 257, Filename_Policy);
   Extra_Name ("sample.txt");
   Extra_Name ("Sample.txt");
   Extra_Name ("../sample.txt");
   Extra_Name ("sample.txt" & ASCII.NUL);
   Extra_Name ("");
   Extra_Name ("other");
   Line (1) := 'G';
   Expect (Good, Key_Trust, False, Invalid);
   Expect (Good, Signature, True, Invalid);
   Expect (Good, Unsupported, True, Unavailable);
   Expect (Good, Execution_Error, True, Failed);
   Expect (Good, Manifest_Format);
   Ada.Text_IO.Put_Line ("Policy checks matched" & Runs'Image);
end Test_Policy;
