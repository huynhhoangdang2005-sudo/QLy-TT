package vn.tronha.tenant;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.Text;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.NumberFormat;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class MainActivity extends Activity {
    private static final int PICK_IMAGE = 7102;
    private static final int GREEN = Color.rgb(20, 92, 69);
    private static final int INK = Color.rgb(32, 53, 43);
    private static final int MUTED = Color.rgb(111, 128, 118);
    private static final int BG = Color.rgb(242, 246, 242);
    private static final int BORDER = Color.rgb(224, 234, 226);
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final NumberFormat currency = NumberFormat.getNumberInstance(new Locale("vi", "VN"));
    private android.content.SharedPreferences prefs;
    private String token = "";
    private String customerName = "";
    private String tab = "room";
    private String activeUtility = "";
    private String electricDataUrl = "";
    private String waterDataUrl = "";
    private Bitmap selectedBitmap;
    private LinearLayout page;
    private LinearLayout content;
    private EditText usernameInput;
    private EditText passwordInput;
    private EditText serverInput;
    private EditText electricReading;
    private EditText waterReading;
    private Button electricSend;
    private Button waterSend;
    private ImageView electricPreview;
    private ImageView waterPreview;
    private TextView electricOcr;
    private TextView waterOcr;
    private TextView electricResult;
    private TextView waterResult;
    private boolean isLoading;
    private LinearLayout roomList;
    private String roomQuery = "";

    private final Runnable refreshTask = new Runnable() {
        @Override public void run() {
            if (!token.isEmpty() && !isFinishing() && "bills".equals(tab)) loadHome(false);
            handler.postDelayed(this, 5000);
        }
    };

    @Override public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences("tenant", MODE_PRIVATE);
        token = prefs.getString("token", "");
        customerName = prefs.getString("name", "");
        showHome();
        handler.postDelayed(refreshTask, 5000);
    }

    @Override protected void onDestroy() {
        handler.removeCallbacks(refreshTask);
        executor.shutdownNow();
        super.onDestroy();
    }

    private void showLogin() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout root = column(); root.setPadding(dp(22), dp(24), dp(22), dp(24));
        root.setGravity(Gravity.CENTER_VERTICAL);
        scroll.addView(root);
        TextView brand = text("⌂  Nhà trọ An Nhiên", 24, GREEN, true); root.addView(brand);
        TextView subtitle = text("Ứng dụng dành cho khách thuê", 14, MUTED, false); root.addView(subtitle, margin(0, 5, 0, 22));
        LinearLayout card = card(); card.setPadding(dp(20), dp(20), dp(20), dp(20)); root.addView(card, match());
        card.addView(text("Đăng nhập", 21, INK, true));
        serverInput = field("Địa chỉ máy chủ (vd. http://192.168.1.20:8765)", false);
        serverInput.setText(prefs.getString("server", ""));
        card.addView(serverInput, margin(0, 8, 0, 10));
        usernameInput = field("Số điện thoại", false); card.addView(usernameInput, margin(0, 8, 0, 10));
        passwordInput = field("Mật khẩu", true); card.addView(passwordInput, margin(0, 0, 0, 14));
        Button login = primary("Đăng nhập"); card.addView(login, match());
        login.setOnClickListener(v -> login());
        setContentView(scroll);
    }

    private void login() {
        String base = serverInput.getText().toString().trim().replaceAll("/+$", "");
        String username = usernameInput.getText().toString().trim();
        String password = passwordInput.getText().toString();
        if (base.isEmpty()) { toast("Ứng dụng chưa được cấu hình dịch vụ. Vui lòng liên hệ chủ trọ."); return; }
        if (username.isEmpty() || password.isEmpty()) { toast("Nhập số điện thoại và mật khẩu."); return; }
        if (!base.startsWith("http://") && !base.startsWith("https://")) base = "http://" + base;
        final String apiBase = base;
        setBusy(true);
        executor.execute(() -> {
            try {
                JSONObject response = request(apiBase, "/api/login", null,
                        new JSONObject().put("username", username).put("password", password));
                token = response.getString("token"); customerName = response.optString("name", "");
                prefs.edit().putString("server", apiBase).putString("token", token).putString("name", customerName).apply();
                runOnUiThread(() -> { setBusy(false); showHome(); });
            } catch (Exception e) { runOnUiThread(() -> { setBusy(false); toast(errorMessage(e)); }); }
        });
    }

    private void showHome() {
        LinearLayout root = column(); root.setBackgroundColor(BG);
        ScrollView scroll = new ScrollView(this);
        page = column(); page.setBackgroundColor(BG); scroll.addView(page);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        LinearLayout header = row(); header.setGravity(Gravity.CENTER_VERTICAL); header.setPadding(dp(18), dp(16), dp(18), dp(12));
        LinearLayout brand = column(); brand.addView(text("Nhà trọ An Nhiên", 20, INK, true));
        brand.addView(text("Chốn ở của bạn, trong tầm tay", 11, MUTED, false)); header.addView(brand, new LinearLayout.LayoutParams(0, -2, 1));
        Button account = button("♙", "account".equals(tab)); header.addView(account); account.setOnClickListener(v -> { tab="account"; showHome(); });
        page.addView(header);
        LinearLayout welcome = column(); welcome.setPadding(dp(20), dp(8), dp(20), dp(16));
        if ("discover".equals(tab)) {
            welcome.addView(text("Tìm một nơi để ở. Chọn một nơi để yêu.", 14, MUTED, false));
        } else if ("room".equals(tab)) {
            welcome.addView(text("Trang chủ", 25, INK, true));
            welcome.addView(text(customerName.isEmpty() ? "Không gian thuê của bạn" : "Xin chào, " + customerName, 13, MUTED, false), margin(0, 4, 0, 0));
        } else if ("meter".equals(tab)) {
            welcome.addView(text("Gửi chỉ số", 25, INK, true));
            welcome.addView(text("Gửi ảnh công tơ điện, nước để quản lý phê duyệt", 13, MUTED, false), margin(0, 4, 0, 0));
        } else if ("bills".equals(tab)) {
            welcome.addView(text("Hóa đơn", 25, INK, true));
            welcome.addView(text("Theo dõi chi phí và hạn thanh toán", 13, MUTED, false), margin(0, 4, 0, 0));
        } else if ("incident".equals(tab)) {
            welcome.addView(text("Báo cáo sự cố", 25, INK, true));
            welcome.addView(text("Gửi yêu cầu hỗ trợ đến chủ trọ", 13, MUTED, false), margin(0, 4, 0, 0));
        } else if ("notices".equals(tab)) {
            welcome.addView(text("Thông báo", 25, INK, true));
            welcome.addView(text("Tin nhắn từ chủ trọ", 13, MUTED, false), margin(0, 4, 0, 0));
        } else {
            welcome.addView(text("Cá nhân", 25, INK, true));
            welcome.addView(text(customerName.isEmpty() ? "Tài khoản khách thuê" : "Xin chào, " + customerName, 13, MUTED, false), margin(0, 4, 0, 0));
        }
        page.addView(welcome);
        content = column(); content.setPadding(dp(16), dp(2), dp(16), dp(28)); page.addView(content);
        if ("room".equals(tab)) {
            if (token.isEmpty()) showLoginPrompt("Đăng nhập để xem thông tin thuê và hóa đơn của bạn.");
            else loadHome(false);
        } else if ("meter".equals(tab)) {
            if (token.isEmpty()) showLoginPrompt("Đăng nhập để gửi chỉ số điện nước cho quản lý phê duyệt.");
            else showMeterForms();
        } else if ("bills".equals(tab)) {
            if (token.isEmpty()) showLoginPrompt("Đăng nhập để xem hóa đơn và hạn thanh toán.");
            else loadHome(false);
        } else if ("incident".equals(tab)) {
            if (token.isEmpty()) showLoginPrompt("Đăng nhập để gửi báo cáo sự cố.");
            else showIncidentForm();
        } else if ("notices".equals(tab)) {
            if(token.isEmpty()) showLoginPrompt("Đăng nhập để xem thông báo từ chủ trọ."); else loadNotifications();
        } else showAccount();

        LinearLayout nav = row(); nav.setBackgroundColor(Color.WHITE); nav.setPadding(dp(8), dp(6), dp(8), dp(6));
        String[][] destinations = {{"⌂\nTrang chủ", "room"}, {"⚡\nGửi chỉ số", "meter"}, {"▤\nHóa đơn", "bills"}, {"♙\nCá nhân", "account"}};
        for (String[] destination : destinations) {
            Button item = button(destination[0], destination[1].equals(tab) || ("notices".equals(tab) && "account".equals(destination[1])));
            item.setTextSize(11);
            nav.addView(item, new LinearLayout.LayoutParams(0, dp(58), 1));
            item.setOnClickListener(v -> { tab=destination[1]; showHome(); });
        }
        root.addView(nav);
        setContentView(root);
    }

    private void showLoginPrompt(String message) {
        LinearLayout box=card(); box.setPadding(dp(20),dp(20),dp(20),dp(20));
        box.addView(text("Đăng nhập khách thuê",18,INK,true));
        box.addView(text(message,13,MUTED,false),margin(0,7,0,13));
        Button login=primary("Đăng nhập"); box.addView(login,match()); login.setOnClickListener(v->showLogin());
        content.addView(box,match());
    }

    private void showAccount() {
        if(token.isEmpty()) {
            showLoginPrompt("Đăng nhập để xem thông tin cá nhân, hóa đơn và thông báo.");
            return;
        }
        LinearLayout box=card(); box.setPadding(dp(18),dp(18),dp(18),dp(18));
        box.addView(text("♙  "+(customerName.isEmpty()?"Khách thuê":customerName),18,INK,true));
        box.addView(text("Tài khoản khách thuê Nhà trọ An Nhiên",12,MUTED,false),margin(0,6,0,14));
        Button incident=button("Báo cáo sự cố",false);box.addView(incident,match());incident.setOnClickListener(v->{tab="incident";showHome();});
        Button notices=button("Thông báo",false); box.addView(notices,match());
        notices.setOnClickListener(v->{tab="notices";showHome();});
        Button password=button("Đổi mật khẩu",false);box.addView(password,margin(0,8,0,0));password.setOnClickListener(v->showPasswordDialog());
        Button logout=button("Đăng xuất",false); box.addView(logout,margin(0,8,0,0)); logout.setOnClickListener(v->logout());
        content.addView(box,match());
    }

    private void showPasswordDialog(){
        LinearLayout form=column();form.setPadding(dp(20),dp(10),dp(20),dp(4));
        EditText current=field("Mật khẩu hiện tại",true);form.addView(current,margin(0,0,0,10));
        EditText next=field("Mật khẩu mới (ít nhất 10 ký tự)",true);form.addView(next,margin(0,0,0,6));
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Đổi mật khẩu").setView(form)
                .setNegativeButton("Hủy",null).setPositiveButton("Lưu mật khẩu mới",null).create();
        dialog.setOnShowListener(ignored->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            String oldValue=current.getText().toString(),newValue=next.getText().toString();
            if(oldValue.isEmpty()){current.setError("Nhập mật khẩu hiện tại");return;}
            if(newValue.length()<10){next.setError("Mật khẩu mới cần ít nhất 10 ký tự");return;}
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(false);
            executor.execute(()->{try{request(apiBase(),"/api/password",token,new JSONObject().put("old_password",oldValue).put("new_password",newValue));runOnUiThread(()->{toast("Đã cập nhật mật khẩu.");dialog.dismiss();});}catch(Exception e){runOnUiThread(()->{dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);toast(errorMessage(e));});}});
        }));
        dialog.show();
    }

    private void showDiscovery() {
        EditText search=field("Bạn muốn sống ở đâu?",false); content.addView(search,margin(0,0,0,12));
        roomList=column();content.addView(roomList);loadPublicRooms();
        search.addTextChangedListener(new android.text.TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int count,int after){}public void onTextChanged(CharSequence s,int st,int before,int count){roomQuery=s.toString();loadPublicRooms();}public void afterTextChanged(android.text.Editable e){}});
    }

    private void loadPublicRooms() {
        if(roomList==null)return;
        String query=roomQuery.trim().toLowerCase(new Locale("vi","VN"));
        String base=apiBase();
        if(base.isEmpty()){roomList.removeAllViews();roomList.addView(emptyCard("Đăng nhập để kết nối máy chủ của chủ trọ và tải danh sách phòng."));return;}
        executor.execute(()->{
            try {
                JSONObject response=request(base,"/api/public/rooms",null,null);JSONArray rooms=response.optJSONArray("rooms");
                runOnUiThread(()->{
                    if(roomList==null)return;roomList.removeAllViews();int count=0;
                    if(rooms!=null)for(int i=0;i<rooms.length();i++){
                        JSONObject room=rooms.optJSONObject(i);if(room==null)continue;
                        String id=room.optString("id"),building=room.optString("building"),note=room.optString("note");
                        String searchable=(id+" "+building+" "+note).toLowerCase(new Locale("vi","VN"));
                        if(query.isEmpty()||searchable.contains(query)){addRoomCard(roomList,room);count++;}
                    }
                    if(count==0)roomList.addView(emptyCard("Chưa có phòng trống phù hợp."));
                });
            }catch(Exception e){runOnUiThread(()->{if(roomList!=null){roomList.removeAllViews();roomList.addView(emptyCard("Không tải được danh sách phòng: "+errorMessage(e)));}});}
        });
    }

    private void addRoomCard(LinearLayout list,JSONObject room) {
        LinearLayout box=card(); box.setClipToOutline(true);
        TextView icon=text("⌂",46,GREEN,true);icon.setGravity(Gravity.CENTER);icon.setBackgroundColor(Color.rgb(229,239,230));box.addView(icon,new LinearLayout.LayoutParams(-1,dp(150)));
        LinearLayout details=column(); details.setPadding(dp(16),dp(13),dp(16),dp(15));
        String id=room.optString("id"),building=room.optString("building"),note=room.optString("note");
        String title=note.contains(".")?note.substring(0,note.indexOf('.')):"Phòng "+id;
        details.addView(text(money(room.optDouble("rent"))+" / tháng",19,GREEN,true));
        details.addView(text(title,16,INK,true),margin(0,5,0,0));
        details.addView(text("⌖  "+building+" · Phòng "+id,12,MUTED,false),margin(0,5,0,0));
        View divider=new View(this); divider.setBackgroundColor(BORDER); LinearLayout.LayoutParams dpLine=new LinearLayout.LayoutParams(-1,dp(1));dpLine.topMargin=dp(10);details.addView(divider,dpLine);
        details.addView(text("□  "+room.optDouble("size")+" m²       ◉  Wifi",11,MUTED,false),margin(0,9,0,0));
        box.addView(details); box.setOnClickListener(v->showRoomDetail(room));
        list.addView(box,margin(0,0,0,14));
    }

    private void showRoomDetail(JSONObject room) {
        LinearLayout details=column();details.setPadding(dp(18),dp(10),dp(18),dp(10));
        String id=room.optString("id"),building=room.optString("building"),note=room.optString("note");
        String title=note.contains(".")?note.substring(0,note.indexOf('.')):"Phòng "+id;
        details.addView(text("Phòng trống",11,MUTED,true),margin(0,12,0,0));
        details.addView(text(title,21,INK,true),margin(0,5,0,0));
        details.addView(text(money(room.optDouble("rent"))+" / tháng",16,GREEN,true),margin(0,7,0,0));
        details.addView(text(building+" · Phòng "+id+" · "+room.optDouble("size")+" m²",13,MUTED,false),margin(0,6,0,0));
        details.addView(text(note,13,MUTED,false),margin(0,6,0,0));
        details.addView(text("Điện "+money(room.optDouble("electric_rate"))+" / kWh · Nước "+money(room.optDouble("water_rate"))+" / m³ · Wifi "+money(room.optDouble("internet_fee"))+" / tháng",12,MUTED,false),margin(0,8,0,0));
        new AlertDialog.Builder(this).setTitle("Chi tiết phòng").setView(details).setPositiveButton("Đóng",null).show();
    }

    private void showMeterForms() {
        content.removeAllViews();
        content.addView(meterCard("Điện", "kWh", true), margin(0, 0, 0, 14));
        content.addView(meterCard("Nước", "m³", false), margin(0, 0, 0, 14));
        TextView help = text("Chọn ảnh để tự đọc và gửi chỉ số. Nếu đọc sai, sửa số rồi bấm gửi lại. Hóa đơn đủ khi có cả điện và nước.", 12, MUTED, false); content.addView(help, margin(3, 0, 3, 12));
        loadReadings();
    }

    private LinearLayout meterCard(String utility, String unit, boolean electric) {
        LinearLayout box = card(); box.setPadding(dp(16), dp(16), dp(16), dp(16));
        box.addView(text((electric ? "⚡  " : "💧  ") + utility, 19, GREEN, true));
        box.addView(text("Chụp ảnh hoặc chọn ảnh công tơ trong thư viện.", 12, MUTED, false), margin(0, 4, 0, 10));
        ImageView preview = new ImageView(this); preview.setScaleType(ImageView.ScaleType.CENTER_CROP); preview.setVisibility(View.GONE);
        preview.setBackground(round(BG, 12));
        LinearLayout.LayoutParams previewParams = new LinearLayout.LayoutParams(-1, dp(170)); previewParams.bottomMargin=dp(9); box.addView(preview, previewParams);
        TextView ocr = text("", 12, GREEN, false); box.addView(ocr, margin(0, 0, 0, 6));
        Button choose = button("Chọn ảnh từ thư viện", false); box.addView(choose, match());
        EditText reading = field("Chỉ số hiện tại (" + unit + ")", false); reading.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL); box.addView(reading, margin(0, 10, 0, 8));
        TextView oldReading = text("Đang tải chỉ số gần nhất…", 11, MUTED, false); box.addView(oldReading, margin(0, 0, 0, 8));
        Button send = primary(electric ? "Gửi / sửa chỉ số điện" : "Gửi / sửa chỉ số nước"); box.addView(send, match());
        TextView result = text("", 12, GREEN, false); box.addView(result, margin(0, 8, 0, 0));
        choose.setOnClickListener(v -> { activeUtility=utility; activePreview=preview; activeOcr=ocr; activeReading=reading; activeResult=result; pickImage(); });
        send.setOnClickListener(v -> sendReading(utility, reading, result, send));
        if (electric) { electricReading=reading; electricPreview=preview; electricOcr=ocr; electricResult=result; electricSend=send; }
        else { waterReading=reading; waterPreview=preview; waterOcr=ocr; waterResult=result; waterSend=send; }
        return box;
    }

    private ImageView activePreview;
    private TextView activeOcr;
    private EditText activeReading;
    private TextView activeResult;

    private void pickImage() {
        Intent intent = new Intent(Intent.ACTION_GET_CONTENT); intent.setType("image/*"); intent.addCategory(Intent.CATEGORY_OPENABLE);
        startActivityForResult(Intent.createChooser(intent, "Chọn ảnh công tơ " + activeUtility.toLowerCase()), PICK_IMAGE);
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != PICK_IMAGE || resultCode != RESULT_OK || data == null || data.getData() == null) return;
        Uri uri=data.getData();
        final String utility=activeUtility;
        final ImageView targetPreview=activePreview;
        final TextView targetOcr=activeOcr;
        final EditText targetReading=activeReading;
        final Button targetSend="Điện".equals(utility)?electricSend:waterSend;
        try {
            InputImage image=InputImage.fromFilePath(this,uri);
            if (targetPreview != null) { targetPreview.setImageURI(uri); targetPreview.setVisibility(View.VISIBLE); }
            if (targetOcr != null) targetOcr.setText("Đang nhận dạng số trên ảnh…");
            TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS).process(image)
                    .addOnSuccessListener(text -> applyOcr(text,targetOcr,targetReading,utility,targetSend))
                    .addOnFailureListener(e -> { if(targetOcr!=null)targetOcr.setText("Chưa đọc được số tự động; vui lòng nhập số bên dưới."); });
            String imageData=compressImage(uri);
            if("Điện".equals(utility))electricDataUrl=imageData;else waterDataUrl=imageData;
        } catch (Exception e) { toast("Không mở được ảnh. Hãy chọn ảnh JPG hoặc PNG khác."); }
    }

    private void applyOcr(Text result,TextView targetOcr,EditText targetReading,String utility,Button targetSend) {
        if (targetOcr == null || targetReading == null) return;
        Matcher matcher=Pattern.compile("\\d+(?:[.,]\\d+)?").matcher(result.getText());
        String best="";
        while (matcher.find()) if (matcher.group().length()>best.length()) best=matcher.group();
        if (best.isEmpty()) targetOcr.setText("Không nhận dạng rõ chỉ số. Vui lòng nhập thủ công.");
        else {
            best=best.replace(',', '.'); targetReading.setText(best);
            targetOcr.setText("Đã đọc được " + best + ". Hãy kiểm tra số rồi bấm gửi để quản lý phê duyệt.");
        }
    }

    private String compressImage(Uri uri) throws Exception {
        Bitmap source;
        try (InputStream stream=getContentResolver().openInputStream(uri)) { source=BitmapFactory.decodeStream(stream); }
        if (source == null) throw new IllegalArgumentException("Ảnh không đọc được");
        int max=1800; float scale=Math.min(1f,(float)max/Math.max(source.getWidth(),source.getHeight()));
        Bitmap bitmap=scale<1f?Bitmap.createScaledBitmap(source,Math.round(source.getWidth()*scale),Math.round(source.getHeight()*scale),true):source;
        ByteArrayOutputStream out=new ByteArrayOutputStream();bitmap.compress(Bitmap.CompressFormat.JPEG,82,out);
        if(bitmap!=source)bitmap.recycle();source.recycle();
        return "data:image/jpeg;base64,"+android.util.Base64.encodeToString(out.toByteArray(),android.util.Base64.NO_WRAP);
    }

    private void sendReading(String utility, EditText readingField, TextView result, Button button) {
        String reading=readingField.getText().toString().trim();
        if(reading.isEmpty()){toast("Nhập chỉ số " + utility.toLowerCase() + " trước khi gửi.");return;}
        String image="Điện".equals(utility)?electricDataUrl:waterDataUrl;
        if(image.isEmpty()) { toast("Chọn ảnh công tơ " + utility.toLowerCase() + " trước khi gửi."); return; }
        String value=reading;
        button.setEnabled(false);result.setText("Đang gửi chỉ số để quản lý phê duyệt…");
        executor.execute(() -> {
            try {
                JSONObject body=new JSONObject().put("utility",utility).put("reading",value).put("ocr_reading",value).put("image",image);
                JSONObject response=request(apiBase(),"/api/readings",token,body);
                runOnUiThread(() -> {
                    String message="Đã gửi chỉ số " + utility.toLowerCase() + ". Hóa đơn sẽ cập nhật sau khi quản lý phê duyệt.";
                    button.setEnabled(true);
                    toast(message);
                    tab="meter";
                    showHome();
                    loadReadings();
                });
            } catch(Exception e) { runOnUiThread(() -> { button.setEnabled(true);result.setText(errorMessage(e)); }); }
        });
    }

    private void loadHome(boolean showLoading) {
        if(isLoading || token.isEmpty())return;isLoading=true;
        if(showLoading && content!=null){content.removeAllViews();content.addView(text("Đang tải hóa đơn…",14,MUTED,false));}
        executor.execute(() -> {
            try {
                JSONObject result=request(apiBase(),"/api/invoices",token,null);JSONArray invoices=result.optJSONArray("invoices");
                runOnUiThread(() -> { isLoading=false;if(content!=null&&("bills".equals(tab)||"room".equals(tab)))renderInvoices(invoices); });
            } catch(Exception e) { runOnUiThread(() -> { isLoading=false;if(showLoading)toast(errorMessage(e)); }); }
        });
    }

    private void renderInvoices(JSONArray invoices) {
        content.removeAllViews();
        if("room".equals(tab)){
            Button incident=primary("🛠  Báo cáo sự cố");content.addView(incident,margin(0,0,0,12));incident.setOnClickListener(v->{tab="incident";showHome();});
        }
        if(invoices==null||invoices.length()==0){content.addView(emptyCard("Chưa có hóa đơn. Hóa đơn sẽ xuất hiện tại đây khi quản lý tạo."));return;}
        for(int i=0;i<invoices.length();i++){
            JSONObject invoice=invoices.optJSONObject(i);if(invoice==null)continue;
            LinearLayout box=card();box.setPadding(dp(16),dp(16),dp(16),dp(16));
            box.addView(text("PHÒNG "+invoice.optString("room")+"  ·  "+invoice.optString("month"),10,GREEN,true));
            box.addView(text("Hóa đơn tháng "+invoice.optString("month"),18,INK,true),margin(0,5,0,0));
            String statusText=invoice.optString("status");
            TextView status=text(statusText,11,statusText.equals("Đã thanh toán")?GREEN:MUTED,true);box.addView(status,margin(0,4,0,0));
            box.addView(text(money(invoice.optDouble("total")),25,INK,true),margin(0,10,0,2));
            box.addView(text("Hạn thanh toán: "+invoice.optString("due"),11,MUTED,false),margin(0,0,0,9));
            LinearLayout details=new LinearLayout(this);details.setOrientation(LinearLayout.VERTICAL);details.setVisibility(View.GONE);
            JSONArray lines=invoice.optJSONArray("lines");if(lines!=null)for(int j=0;j<lines.length();j++){
                JSONObject line=lines.optJSONObject(j);if(line==null)continue;
                String detail=line.optString("name")+"  ·  "+line.optDouble("qty")+" "+line.optString("unit")+" × "+money(line.optDouble("rate"));
                LinearLayout row=row();row.setPadding(0,dp(9),0,dp(9));row.addView(text(detail,12,MUTED,false),new LinearLayout.LayoutParams(0,-2,1));row.addView(text(money(line.optDouble("amount")),12,INK,true));details.addView(row);
                View divider=new View(this);divider.setBackgroundColor(BORDER);details.addView(divider,new LinearLayout.LayoutParams(-1,dp(1)));
            }
            Button detailButton=button("Chi tiết các khoản phí",false);box.addView(detailButton,margin(0,4,0,2));
            detailButton.setOnClickListener(v->{boolean open=details.getVisibility()!=View.VISIBLE;details.setVisibility(open?View.VISIBLE:View.GONE);detailButton.setText(open?"Ẩn chi tiết":"Chi tiết các khoản phí");});
            box.addView(details);
            if("Chưa thanh toán".equals(statusText)||"Chờ thanh toán".equals(statusText)){
                Button pay=primary("Chờ thanh toán".equals(statusText)?"Mở mã QR":"Thanh toán bằng QR");box.addView(pay,margin(0,10,0,0));
                pay.setOnClickListener(v->requestInvoicePayment(invoice.optString("id")));
            }else if("Chờ xác nhận thanh toán".equals(statusText)){
                TextView pending=text("Đã gửi xác nhận · Đang chờ chủ trọ kiểm tra",12,MUTED,true);box.addView(pending,margin(0,10,0,0));
            }
            content.addView(box,margin(0,0,0,12));
        }
    }

    private void showIncidentForm(){
        LinearLayout box=card();box.setPadding(dp(18),dp(18),dp(18),dp(18));
        String[] categories={"Điện, nước","Wifi","Gửi xe","Thiết bị phòng","Khác"};
        android.widget.Spinner picker=new android.widget.Spinner(this);android.widget.ArrayAdapter<String> adapter=new android.widget.ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,categories);picker.setAdapter(adapter);box.addView(text("Loại sự cố",13,INK,true));box.addView(picker,margin(0,6,0,12));
        EditText detail=field("Mô tả tình trạng và vị trí xảy ra",false);detail.setSingleLine(false);detail.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE|InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);detail.setMinLines(5);detail.setGravity(Gravity.TOP|Gravity.START);box.addView(detail,margin(0,0,0,12));
        Button submit=primary("Gửi báo cáo sự cố");box.addView(submit,match());
        submit.setOnClickListener(v->{String value=detail.getText().toString().trim();String category=picker.getSelectedItem().toString();if(value.length()<5){toast("Mô tả sự cố cần ít nhất 5 ký tự.");return;}submit.setEnabled(false);executor.execute(()->{try{JSONObject body=new JSONObject().put("category",category).put("detail",value);JSONObject response=request(apiBase(),"/api/incidents",token,body);runOnUiThread(()->{submit.setEnabled(true);toast(response.optString("message","Đã gửi báo cáo sự cố."));tab="room";showHome();});}catch(Exception e){runOnUiThread(()->{submit.setEnabled(true);toast(errorMessage(e));});}});});
        content.addView(box,match());
    }

    private void requestInvoicePayment(String invoiceId){
        executor.execute(()->{try{JSONObject body=new JSONObject();body.put("invoice",invoiceId);JSONObject result=request(apiBase(),"/api/invoices/pay",token,body);runOnUiThread(()->{showPaymentQr(result);loadHome(false);});}catch(Exception e){runOnUiThread(()->toast(errorMessage(e)));}});
    }

    private void showPaymentQr(JSONObject payment){
        LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(20),dp(12),dp(20),dp(8));
        TextView amount=text(money(payment.optDouble("amount")),25,GREEN,true);amount.setGravity(Gravity.CENTER);box.addView(amount,margin(0,0,0,8));
        ImageView qr=new ImageView(this);qr.setAdjustViewBounds(true);qr.setScaleType(ImageView.ScaleType.FIT_CENTER);box.addView(qr,new LinearLayout.LayoutParams(-1,dp(300)));
        TextView account=text(payment.optString("bank")+" · "+payment.optString("account_name")+"\n"+payment.optString("account"),12,INK,true);account.setGravity(Gravity.CENTER);box.addView(account,margin(0,8,0,0));
        TextView reference=text("Nội dung chuyển khoản: "+payment.optString("reference"),13,GREEN,true);reference.setGravity(Gravity.CENTER);box.addView(reference,margin(0,8,0,0));
        boolean autoConfirmation=payment.optBoolean("auto_confirmation",false);
        box.addView(text(autoConfirmation?"Quét QR và giữ nguyên số tiền, nội dung. Hệ thống tự xác nhận khi ngân hàng gửi thông báo.":"Quét QR, chuyển khoản đúng số tiền. Sau đó bấm Tôi đã chuyển khoản để chủ trọ xác nhận.",11,MUTED,false),margin(0,10,0,0));
        new AlertDialog.Builder(this).setTitle("Thanh toán hóa đơn").setView(box).setNegativeButton("Đóng",null)
                .setPositiveButton(autoConfirmation?"Chưa cập nhật? Báo đã chuyển khoản":"Tôi đã chuyển khoản",(d,w)->reportInvoicePayment(payment.optString("invoice"))).show();
        executor.execute(()->{try{HttpURLConnection connection=(HttpURLConnection)new URL(payment.optString("qr_url")).openConnection();connection.setConnectTimeout(12000);connection.setReadTimeout(12000);Bitmap bitmap=BitmapFactory.decodeStream(connection.getInputStream());connection.disconnect();runOnUiThread(()->{if(bitmap!=null)qr.setImageBitmap(bitmap);});}catch(Exception e){runOnUiThread(()->toast("Không tải được mã QR. Kiểm tra kết nối Internet."));}});
    }

    private void reportInvoicePayment(String invoiceId){
        executor.execute(()->{try{JSONObject body=new JSONObject().put("invoice",invoiceId);request(apiBase(),"/api/invoices/payment-report",token,body);runOnUiThread(()->{toast("Đã báo chuyển khoản. Chủ trọ sẽ xác nhận sau khi kiểm tra.");tab="bills";loadHome(false);});}catch(Exception e){runOnUiThread(()->toast(errorMessage(e)));}});
    }

    private void loadReadings() {
        if(token.isEmpty())return;
        executor.execute(() -> { try {
            JSONObject r=request(apiBase(),"/api/readings",token,null);JSONArray rows=r.optJSONArray("readings");
            runOnUiThread(() -> {
                String electric="Chưa có chỉ số điện trước đó.",water="Chưa có chỉ số nước trước đó.";
                if(rows!=null)for(int i=0;i<rows.length();i++){JSONObject x=rows.optJSONObject(i);if(x==null)continue;String label=x.optString("utility")+" gần nhất: "+x.optDouble("reading")+" ("+x.optString("status")+").";if("Điện".equals(x.optString("utility"))&&electric.startsWith("Chưa"))electric=label;if("Nước".equals(x.optString("utility"))&&water.startsWith("Chưa"))water=label;}
                if(electricReading!=null)electricReading.setHint(electric);if(waterReading!=null)waterReading.setHint(water);
            });
        }catch(Exception ignored){} });
    }

    private void loadNotifications() {
        if(token.isEmpty())return;
        executor.execute(() -> { try {
            JSONObject r=request(apiBase(),"/api/notifications",token,null);JSONArray rows=r.optJSONArray("notifications");
            runOnUiThread(() -> { content.removeAllViews();if(rows==null||rows.length()==0){content.addView(emptyCard("Bạn chưa có thông báo."));return;}
                for(int i=0;i<rows.length();i++){JSONObject n=rows.optJSONObject(i);if(n==null)continue;LinearLayout box=card();box.setPadding(dp(15),dp(14),dp(15),dp(14));box.addView(text(n.optString("title"),14,INK,true));box.addView(text(n.optString("body"),12,MUTED,false),margin(0,4,0,5));box.addView(text(n.optString("created_at"),10,MUTED,false));content.addView(box,margin(0,0,0,10));}
            });
        }catch(Exception e){runOnUiThread(()->toast(errorMessage(e)));} });
    }

    private JSONObject request(String base,String path,String auth,JSONObject body)throws Exception{
        URL url=new URL(base.replaceAll("/+$","")+path);HttpURLConnection conn=(HttpURLConnection)url.openConnection();conn.setConnectTimeout(10000);conn.setReadTimeout(15000);conn.setRequestProperty("Accept","application/json");
        if(auth!=null&&!auth.isEmpty())conn.setRequestProperty("Authorization","Bearer "+auth);
        if(body!=null){conn.setRequestMethod("POST");conn.setDoOutput(true);conn.setRequestProperty("Content-Type","application/json; charset=utf-8");try(java.io.OutputStream out=conn.getOutputStream()){out.write(body.toString().getBytes("UTF-8"));}}
        int code=conn.getResponseCode();InputStream stream=code>=400?conn.getErrorStream():conn.getInputStream();ByteArrayOutputStream bytes=new ByteArrayOutputStream();byte[] buffer=new byte[8192];int n;while((n=stream.read(buffer))!=-1)bytes.write(buffer,0,n);stream.close();JSONObject response=new JSONObject(bytes.toString("UTF-8"));conn.disconnect();if(code>=400)throw new Exception(response.optString("error","Máy chủ từ chối yêu cầu."));return response;
    }

    private String apiBase(){return prefs.getString("server","");}
    private void logout(){executor.execute(()->{try{request(apiBase(),"/api/logout",token,new JSONObject());}catch(Exception ignored){}runOnUiThread(()->{token="";customerName="";prefs.edit().remove("token").remove("name").apply();tab="account";showHome();});});}
    private String money(double value){return currency.format(value)+" ₫";}
    private String errorMessage(Exception e){String m=e.getMessage();return m==null?"Không kết nối được máy chủ.":m;}
    private void setBusy(boolean busy){if(usernameInput!=null)usernameInput.setEnabled(!busy);if(passwordInput!=null)passwordInput.setEnabled(!busy);}
    private void toast(String message){Toast.makeText(this,message,Toast.LENGTH_LONG).show();}
    private TextView emptyCard(String message){LinearLayout box=card();box.setPadding(dp(18),dp(22),dp(18),dp(22));TextView t=text(message,13,MUTED,false);box.addView(t);return t;}
    private LinearLayout column(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    private LinearLayout row(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.HORIZONTAL);return l;}
    private LinearLayout card(){LinearLayout l=column();l.setBackground(round(Color.WHITE,18));return l;}
    private GradientDrawable round(int color,int radius){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));d.setStroke(dp(1),BORDER);return d;}
    private TextView text(String value,int size,int color,boolean bold){TextView t=new TextView(this);t.setText(value);t.setTextSize(size);t.setTextColor(color);t.setGravity(Gravity.CENTER_VERTICAL);if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;}
    private EditText field(String hint,boolean secret){EditText e=new EditText(this);e.setSingleLine(true);e.setTextSize(14);e.setHint(hint);e.setPadding(dp(12),dp(10),dp(12),dp(10));e.setBackground(round(Color.rgb(251,253,251),10));if(secret)e.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);else if(hint.toLowerCase().contains("đăng nhập")||hint.toLowerCase().contains("điện thoại"))e.setInputType(InputType.TYPE_CLASS_TEXT);return e;}
    private Button button(String label,boolean selected){Button b=new Button(this);b.setText(label);b.setTextSize(12);b.setAllCaps(false);b.setTextColor(selected?Color.WHITE:GREEN);b.setBackground(round(selected?GREEN:Color.WHITE,12));return b;}
    private Button primary(String label){Button b=new Button(this);b.setText(label);b.setTextSize(14);b.setAllCaps(false);b.setTypeface(Typeface.DEFAULT,Typeface.BOLD);b.setTextColor(Color.WHITE);b.setBackground(round(GREEN,12));return b;}
    private int dp(int v){return Math.round(v*getResources().getDisplayMetrics().density);}
    private LinearLayout.LayoutParams match(){return new LinearLayout.LayoutParams(-1,-2);}
    private LinearLayout.LayoutParams margin(int l,int t,int r,int b){LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(dp(l),dp(t),dp(r),dp(b));return p;}
}
