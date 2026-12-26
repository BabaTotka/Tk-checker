# R8 / ProGuard Release Rules for Steam Checker (Flet / Flutter Android)
-keep class io.flutter.app.** { *; }
-keep class io.flutter.plugin.** { *; }
-keep class io.flutter.util.** { *; }
-keep class io.flutter.view.** { *; }
-keep class io.flutter.** { *; }
-keep class io.flutter.plugins.** { *; }
-keep class com.flet.** { *; }
-keep class com.chaquo.** { *; }
-keep class org.python.** { *; }

# Remove Android Log.d / Log.v debug calls in release builds
-assumenosideeffects class android.util.Log {
    public static boolean isLoggable(java.lang.String, int);
    public static int v(...);
    public static int d(...);
}
