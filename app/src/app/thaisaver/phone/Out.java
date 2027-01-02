// Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
package app.thaisaver.phone;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.File;
import java.io.FileNotFoundException;

/** The one file that is being shared with another app. Closed to every app but the one that the person picks. */
public class Out extends ContentProvider {
    static File folder(android.content.Context c) {
        return new File(c.getCacheDir(), "out");
    }

    private File file(Uri uri) throws FileNotFoundException {
        File f = new File(folder(getContext()), new File(String.valueOf(uri.getLastPathSegment())).getName());
        if (!f.isFile()) throw new FileNotFoundException();
        return f;
    }

    @Override public boolean onCreate() { return true; }

    @Override public String getType(Uri uri) {
        return String.valueOf(uri).endsWith(".png") ? "image/png" : "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
    }

    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        return ParcelFileDescriptor.open(file(uri), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override public Cursor query(Uri uri, String[] which, String where, String[] args, String order) {
        try {
            File f = file(uri);
            MatrixCursor c = new MatrixCursor(new String[] {OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE});
            c.addRow(new Object[] {f.getName(), f.length()});
            return c;
        } catch (FileNotFoundException e) {
            return null;
        }
    }

    @Override public Uri insert(Uri uri, ContentValues v) { return null; }
    @Override public int delete(Uri uri, String where, String[] args) { return 0; }
    @Override public int update(Uri uri, ContentValues v, String where, String[] args) { return 0; }
}
