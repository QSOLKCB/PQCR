--  Linux binary stdin adapter outside the SPARK model. Exercise grammar
--  alone by supplying fixed metadata and a synthetic positive verdict.
with Ada.Command_Line;
with Ada.Text_IO;
with GNAT.OS_Lib;
with Archive_Policy; use Archive_Policy;

procedure Read_Manifest is
   Raw   : String (1 .. Buffer'Length + 1) := (others => ASCII.NUL);
   Used  : Natural := 0;
   Count : Integer;
begin
   while Used < Raw'Length loop
      Count := GNAT.OS_Lib.Read
        (GNAT.OS_Lib.Standin, Raw (Used + 1)'Address, Raw'Length - Used);
      if Count < 0 then
         Ada.Text_IO.Put_Line ("EXECUTION_ERROR");
         Ada.Command_Line.Set_Exit_Status (2);
         return;
      end if;
      exit when Count = 0;
      Used := Used + Count;
   end loop;

   declare
      Files : constant Inventory :=
        (Bytes => (Payload => 15, Manifest => Used, Public_Key => 1952,
                   Detached_Signature => 3309), Extra => False);
      R : constant Result := Inspect (Files, True, Verified, Raw (Buffer'Range));
   begin
      if R.Status = Digest_Ready then
         Ada.Text_IO.Put_Line ("DIGEST_READY " & R.Digest);
      else
         Ada.Text_IO.Put_Line (R.Status'Image);
         Ada.Command_Line.Set_Exit_Status (Ada.Command_Line.Failure);
      end if;
   end;
end Read_Manifest;
