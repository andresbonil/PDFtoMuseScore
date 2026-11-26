-- Sheet Music to MuseScore
-- Double-click to pick PDFs, or drop PDFs onto the app icon.

property appTitle : "Sheet Music to MuseScore"

on run
	set picked to {}
	try
		set picked to choose file with prompt "Choose the sheet music PDF(s) you want to convert:" of type {"com.adobe.pdf", "public.png", "public.jpeg", "public.tiff"} with multiple selections allowed
	on error number -128
		return -- user pressed Cancel
	end try
	convertFiles(picked)
end run

on open droppedItems
	convertFiles(droppedItems)
end open

on convertFiles(fileList)
	set myPath to POSIX path of (path to me)
	set scriptPath to myPath & "Contents/Resources/convert.sh"
	-- First launch after download: clear the "downloaded from internet" flag on our own files
	try
		do shell script "xattr -dr com.apple.quarantine " & quoted form of myPath
	end try

	set total to count of fileList
	set created to {}
	set failed to {}
	set progress total steps to total
	set progress completed steps to 0
	set progress description to "Converting sheet music…"
	set progress additional description to "This usually takes under a minute per page. Please wait."

	repeat with i from 1 to total
		set f to item i of fileList
		set inPath to POSIX path of f
		set fileName to do shell script "basename " & quoted form of inPath
		set progress description to "Reading music in “" & fileName & "” (" & i & " of " & total & ")"
		set outDir to do shell script "dirname " & quoted form of inPath
		-- If we can't write next to the original, save to the Desktop instead
		try
			do shell script "test -w " & quoted form of outDir
		on error
			set outDir to POSIX path of (path to desktop folder)
		end try
		try
			with timeout of 14400 seconds
				set res to do shell script "/bin/bash " & quoted form of scriptPath & " " & quoted form of inPath & " " & quoted form of outDir & " 2>/dev/null"
			end timeout
			repeat with ln in paragraphs of res
				if ln starts with "OUT:" then set end of created to (text 5 thru -1 of ln)
			end repeat
		on error errMsg number errNum
			set end of failed to fileName
		end try
		set progress completed steps to i
	end repeat

	showResults(created, failed)
end convertFiles

on showResults(created, failed)
	set nOK to count of created
	set msg to ""
	if nOK > 0 then
		set usedMxl to false
		repeat with p in created
			if p ends with ".mxl" then set usedMxl to true
		end repeat
		if nOK = 1 then
			set msg to "Done! Your score was saved as:" & return & (do shell script "basename " & quoted form of (item 1 of created))
		else
			set msg to "Done! " & nOK & " score files were created."
		end if
		set msg to msg & return & return & "It was saved in the same folder as your PDF."
		if usedMxl then set msg to msg & return & return & "Tip: MuseScore isn't installed on this Mac, so the score was saved as a MusicXML (.mxl) file. MuseScore opens these directly — get it free at musescore.org."
		set msg to msg & return & return & "Note: automatic reading is not perfect. Check the notes in MuseScore and fix any mistakes."
	end if
	if (count of failed) > 0 then
		set AppleScript's text item delimiters to return
		set msg to msg & return & return & "These files could not be converted (the music may be handwritten, blurry, or very complex):" & return & (failed as text)
		set AppleScript's text item delimiters to ""
	end if

	if nOK = 0 then
		display dialog msg buttons {"OK"} default button "OK" with title appTitle with icon caution
		return
	end if

	set choice to button returned of (display dialog msg buttons {"Close", "Show in Finder", "Open Score"} default button "Open Score" with title appTitle with icon note)
	if choice is "Open Score" then
		try
			do shell script "open " & quoted form of (item 1 of created)
		on error
			display dialog "No app on this Mac can open the score yet. Install MuseScore (free at musescore.org), then double-click the file." buttons {"OK"} default button "OK" with title appTitle
			do shell script "open -R " & quoted form of (item 1 of created)
		end try
	else if choice is "Show in Finder" then
		do shell script "open -R " & quoted form of (item 1 of created)
	end if
end showResults
