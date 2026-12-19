import 'dart:ui';

import 'package:flutter/src/painting/text_style.dart';
import 'package:google_fonts/google_fonts.dart';

abstract class AppFonts{
static TextStyle get cairo => GoogleFonts.cairo();

  static TextStyle get cairoLight =>
      GoogleFonts.cairo(fontWeight: FontWeight.w300);

  static TextStyle get cairoRegular =>
      GoogleFonts.cairo(fontWeight: FontWeight.w400);

  static TextStyle get cairoMedium =>
      GoogleFonts.cairo(fontWeight: FontWeight.w500);

  static TextStyle get cairoSemiBold =>
      GoogleFonts.cairo(fontWeight: FontWeight.w600);

  static TextStyle get cairoBold =>
      GoogleFonts.cairo(fontWeight: FontWeight.w700);

  static TextStyle get cairoExtraBold =>
      GoogleFonts.cairo(fontWeight: FontWeight.w800);

  static TextStyle get cairoBlack =>
      GoogleFonts.cairo(fontWeight: FontWeight.w900);  
} 

