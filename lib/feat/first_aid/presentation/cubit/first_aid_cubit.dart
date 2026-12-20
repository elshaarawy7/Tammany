import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:tamenny/feat/first_aid/domain/usecase/get_first_aid_items_usecase.dart';
import 'package:tamenny/feat/first_aid/presentation/cubit/first_aid_state.dart';

/// Manages loading and live-searching offline first-aid cases.
class FirstAidCubit extends Cubit<FirstAidState> {
  FirstAidCubit(this.getFirstAidItemsUseCase)
      : super(const FirstAidInitial());

  final GetFirstAidItemsUseCase getFirstAidItemsUseCase;

  /// Loads offline first-aid items for [language] (defaults to `'ar'`).
  Future<void> loadFirstAidItems({String language = 'ar'}) async {
    emit(const FirstAidLoading());

    final result = await getFirstAidItemsUseCase(language: language);
    if (isClosed) return;

    result.fold(
      (failure) => emit(FirstAidError(failure.message)),
      (items) => emit(
        FirstAidLoaded(
          allItems: items,
          filteredItems: items,
          language: language,
        ),
      ),
    );
  }

  /// Filters the loaded items live across `question`, `tag`, `specialty`, and `content`.
  void search(String query) {
    final current = state;
    if (current is! FirstAidLoaded) return;

    final filtered = query.trim().isEmpty
        ? current.allItems
        : current.allItems
            .where((item) => item.matchesQuery(query))
            .toList(growable: false);

    emit(
      FirstAidLoaded(
        allItems: current.allItems,
        filteredItems: filtered,
        searchQuery: query,
        language: current.language,
      ),
    );
  }
}
