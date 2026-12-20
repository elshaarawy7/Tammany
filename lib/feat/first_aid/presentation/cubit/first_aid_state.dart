import 'package:equatable/equatable.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';

abstract class FirstAidState extends Equatable {
  const FirstAidState();

  @override
  List<Object?> get props => [];
}

class FirstAidInitial extends FirstAidState {
  const FirstAidInitial();
}

class FirstAidLoading extends FirstAidState {
  const FirstAidLoading();
}

class FirstAidLoaded extends FirstAidState {
  const FirstAidLoaded({
    required this.allItems,
    required this.filteredItems,
    this.searchQuery = '',
    this.language = 'ar',
  });

  final List<FirstAidItem> allItems;
  final List<FirstAidItem> filteredItems;
  final String searchQuery;
  final String language;

  @override
  List<Object?> get props => [allItems, filteredItems, searchQuery, language];
}

class FirstAidError extends FirstAidState {
  const FirstAidError(this.message);

  final String message;

  @override
  List<Object?> get props => [message];
}
