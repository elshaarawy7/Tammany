import 'package:flutter/widgets.dart';
import 'package:gap/gap.dart';

class FirstAidPageBody extends StatelessWidget {
  const FirstAidPageBody({super.key});

  @override
  Widget build(BuildContext context) {
    return CustomScrollView(
      slivers: [
        SliverGap(20) , 
      ],
    );
  }
}