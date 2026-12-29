package body Archive_Policy with SPARK_Mode is
   procedure Add (Files : in out Inventory; Name : String; Length : Natural) is
      Kind : constant File_Kind := Identify (Name);
   begin
      if Kind = Other or else Files.Bytes (Kind) /= Missing then
         Files.Extra := True;
      else
         Files.Bytes (Kind) := Length;
      end if;
   end Add;

   function Preflight (Files : Inventory; Trusted : Boolean) return Gate is
   begin
      for F in Required_File loop
         if Files.Bytes (F) = Missing then
            return Required_Input;
         end if;
         pragma Loop_Invariant
           (for all K in Required_File'First .. F => Files.Bytes (K) /= Missing);
      end loop;
      if not Within_Policy (Files) then
         return Filename_Policy;
      elsif not Trusted then
         return Key_Trust;
      end if;
      return Verify_Signature;
   end Preflight;

   function Inspect
     (Files : Inventory; Trusted : Boolean; Check : Verdict; Data : Buffer)
      return Result
   is
   begin
      case Preflight (Files, Trusted) is
         when Required_Input => return (Status => Required_Input);
         when Filename_Policy => return (Status => Filename_Policy);
         when Key_Trust => return (Status => Key_Trust);
         when Verify_Signature => null;
      end case;
      case Check is
         when Invalid => return (Status => Signature);
         when Unavailable => return (Status => Unsupported);
         when Failed => return (Status => Execution_Error);
         when Verified => null;
      end case;

      if Files.Bytes (Manifest) /= 77
        or else Data (65 .. 77) /= "  sample.txt" & ASCII.LF
      then
         return (Status => Manifest_Format);
      end if;
      for I in Digest_Text'Range loop
         if Data (I) not in '0' .. '9' | 'a' .. 'f' then
            return (Status => Manifest_Format);
         end if;
         pragma Loop_Invariant
           (for all J in 1 .. I => Data (J) in '0' .. '9' | 'a' .. 'f');
      end loop;
      return (Status => Digest_Ready, Digest => Data (1 .. 64));
   end Inspect;
end Archive_Policy;
