import 'package:flutter/material.dart';
import 'theme.dart';

class TheCureApp extends StatelessWidget {
  const TheCureApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'THE CURE',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      home: const Scaffold(
        body: Center(
          child: Text('THE CURE – Patient App'),
        ),
      ),
    );
  }
}
