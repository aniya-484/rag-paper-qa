# Bugs & Fixes

## BUG-001: pdf.page_count accessed after pdf.close()

**File:** backend/routers/pdf.py

**What broke:** Called pdf.close() before accessing pdf.page_count in the return statement. PyMuPDF throws ValueError once the document is closed.

**Why not move close() after return:** return exits the function immediately, close() would never execute, leaking memory.

**Fix:** Saved pdf.page_count into a variable before closing, then used that variable in the return statement.

**Concept:** Resource management, release resources only after 
you're done with everything you need from them.

