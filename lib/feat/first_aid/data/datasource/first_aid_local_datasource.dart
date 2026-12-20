import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';

abstract class FirstAidLocalDatasource {
  Future<List<FirstAidItem>> loadAllItems();
}

/// Loads and caches offline first-aid items from the local JSON asset.
class FirstAidLocalDatasourceImpl implements FirstAidLocalDatasource {
  FirstAidLocalDatasourceImpl({
    AssetBundle? bundle,
    this.assetPath = 'assets/data/first_aid_clean_rag.json',
  }) : _bundle = bundle ?? rootBundle;

  final AssetBundle _bundle;
  final String assetPath;

  List<FirstAidItem>? _cachedItems;

  @override
  Future<List<FirstAidItem>> loadAllItems() async {
    if (_cachedItems != null) {
      return _cachedItems!;
    }

    final rawJson = await _bundle.loadString(assetPath);
    final decoded = jsonDecode(rawJson) as List<dynamic>;
    _cachedItems = decoded
        .whereType<Map<String, dynamic>>()
        .map(FirstAidItem.fromJson)
        .toList(growable: false);

    return _cachedItems!;
  }
}
