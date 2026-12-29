--  Pure model of the PQCR-001 boundary. No filesystem or provider access.
package Archive_Policy with SPARK_Mode, Pure is
   type File_Kind is (Payload, Manifest, Public_Key, Detached_Signature, Other);
   subtype Required_File is File_Kind range Payload .. Detached_Signature;
   subtype Byte_Count is Integer range -1 .. Integer'Last;
   Missing : constant := -1;
   type Sizes is array (Required_File) of Byte_Count;
   type Inventory is record
      Bytes : Sizes := (others => Missing);
      Extra : Boolean := False;
   end record;

   function Identify (Name : String) return File_Kind is
     (if Name = "sample.txt" then Payload
      elsif Name = "manifest.txt" then Manifest
      elsif Name = "public.key" then Public_Key
      elsif Name = "manifest.sig" then Detached_Signature
      else Other);

   --  Preserve the first length. Unknown or repeated names poison the set.
   procedure Add (Files : in out Inventory; Name : String; Length : Natural)
     with Global => null,
          Post =>
            (if Identify (Name) = Other
               or else Files'Old.Bytes (Identify (Name)) /= Missing
             then Files.Extra and Files.Bytes = Files'Old.Bytes
             else Files.Extra = Files'Old.Extra
               and Files.Bytes =
                 (Files'Old.Bytes with delta Identify (Name) => Length));

   subtype Buffer is String (1 .. 256);
   subtype Digest_Text is String (1 .. 64);
   function Complete (Files : Inventory) return Boolean is
     (for all F in Required_File => Files.Bytes (F) /= Missing);
   function Within_Policy (Files : Inventory) return Boolean is
     (not Files.Extra and Files.Bytes (Public_Key) = 1952
      and Files.Bytes (Detached_Signature) = 3309
      and Files.Bytes (Payload) in 1 .. 4096
      and Files.Bytes (Manifest) in 1 .. Buffer'Length);

   type Outcome is (Required_Input, Filename_Policy, Key_Trust, Verify_Signature,
                    Signature, Unsupported, Execution_Error, Manifest_Format, Digest_Ready);
   subtype Gate is Outcome range Required_Input .. Verify_Signature;
   function Preflight (Files : Inventory; Trusted : Boolean) return Gate
     with Global => null,
          Post => Preflight'Result =
            (if not Complete (Files) then Required_Input
             elsif not Within_Policy (Files) then Filename_Policy
             elsif not Trusted then Key_Trust
             else Verify_Signature);

   type Verdict is (Verified, Invalid, Unavailable, Failed);
   type Result (Status : Outcome) is record
      case Status is
         when Digest_Ready => Digest : Digest_Text;
         when others => null;
      end case;
   end record;

   function Grammar (Data : Buffer; Length : Byte_Count) return Boolean is
     (Length = 77 and then Data (65 .. 77) = "  sample.txt" & ASCII.LF
      and then (for all I in Digest_Text'Range => Data (I) in '0' .. '9' | 'a' .. 'f'));

   --  The caller supplies the verdict for these exact bytes. No archive
   --  acceptance is possible here. The digest still needs to be checked.
   function Inspect
     (Files : Inventory; Trusted : Boolean; Check : Verdict; Data : Buffer)
      return Result
     with Global => null,
          Post =>
            Inspect'Result.Status =
              (if not Complete (Files) then Required_Input
               elsif not Within_Policy (Files) then Filename_Policy
               elsif not Trusted then Key_Trust
               elsif Check = Invalid then Signature
               elsif Check = Unavailable then Unsupported
               elsif Check = Failed then Execution_Error
               elsif not Grammar (Data, Files.Bytes (Manifest)) then Manifest_Format
               else Digest_Ready)
            and then (if Inspect'Result.Status = Digest_Ready then
                         Inspect'Result.Digest = Data (1 .. 64));
end Archive_Policy;
